#include "LocationManager.h"
#include "EventManager.h"
#include "Actuators.h"
#include "NetworkManager.h"
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <LittleFS.h>
#include <time.h>

static GeoLocationData geo;
static unsigned long lastLookupAttemptMs = 0;
static const unsigned long GEO_REFRESH_INTERVAL_MS = 3600000UL; // 1 hora
static const unsigned long GEO_RETRY_INTERVAL_MS   = 120000UL;  // 2 minutos em caso de falha

static void resolveReversePlaceName(float lat, float lon, char* outPlace, size_t outLen) {
  strlcpy(outPlace, geo.city, outLen);
  if (WiFi.status() != WL_CONNECTED || ESP.getMaxAllocHeap() < 24576U) return;

  WiFiClient client;
  HTTPClient http;
  http.setTimeout(2200);
  http.setUserAgent("Atalaia3-ESP32/5.0");

  String revUrl = "http://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=" +
                  String(lat, 5) + "&lon=" + String(lon, 5) + "&zoom=16";
  if (!http.begin(client, revUrl)) return;

  int code = http.GET();
  if (code == HTTP_CODE_OK) {
    String body = http.getString();
    JsonDocument rdoc;
    if (deserializeJson(rdoc, body) == DeserializationError::Ok) {
      const char* disp = rdoc["display_name"] | "";
      if (strlen(disp) > 0) {
        String sDisp = String(disp);
        int comma1 = sDisp.indexOf(',');
        int comma2 = (comma1 > 0) ? sDisp.indexOf(',', comma1 + 1) : -1;
        if (comma2 > 0) {
          sDisp = sDisp.substring(0, comma2);
        }
        strlcpy(outPlace, sDisp.c_str(), outLen);
      }
    }
  }
  http.end();
}

static void saveGeoCacheToFlash() {
  File f = LittleFS.open(FILE_GEO_CACHE, "w");
  if (!f) return;

  JsonDocument doc;
  doc["valid"]       = geo.hasValidFix;
  doc["country"]     = geo.country;
  doc["region"]      = geo.region;
  doc["city"]        = geo.city;
  doc["place"]       = geo.placeName;
  doc["tz"]          = geo.timezone;
  doc["method"]      = geo.method;
  doc["accuracy"]    = geo.accuracyLabel;
  doc["updated_str"] = geo.lastUpdateText;
  doc["lat"]         = geo.latitude;
  doc["lon"]         = geo.longitude;
  doc["source"]      = geo.source;
  doc["ts_unix"]     = geo.lastUpdateUnix;

  serializeJson(doc, f);
  f.close();
}

static bool loadGeoCacheFromFlash() {
  if (!LittleFS.exists(FILE_GEO_CACHE)) return false;
  File f = LittleFS.open(FILE_GEO_CACHE, "r");
  if (!f) return false;

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, f);
  f.close();
  if (err) return false;

  bool v = doc["valid"] | false;
  if (!v) return false;

  geo.hasValidFix = true;
  geo.isStale     = true;
  strlcpy(geo.country,       doc["country"]     | "Desconhecido", sizeof(geo.country));
  strlcpy(geo.region,        doc["region"]      | "Desconhecida", sizeof(geo.region));
  strlcpy(geo.city,          doc["city"]        | "Desconhecida", sizeof(geo.city));
  strlcpy(geo.placeName,     doc["place"]       | geo.city,       sizeof(geo.placeName));
  strlcpy(geo.timezone,      doc["tz"]          | "UTC",          sizeof(geo.timezone));
  strlcpy(geo.method,        doc["method"]      | "IP Geolocation", sizeof(geo.method));
  strlcpy(geo.accuracyLabel, doc["accuracy"]    | "Aproximada (IP)", sizeof(geo.accuracyLabel));
  strlcpy(geo.lastUpdateText,doc["updated_str"] | "Cache Local",   sizeof(geo.lastUpdateText));
  geo.latitude       = doc["lat"] | 0.0f;
  geo.longitude      = doc["lon"] | 0.0f;
  strlcpy(geo.source,        doc["source"]      | "Cache Local (IP)", sizeof(geo.source));
  geo.lastUpdateUnix = doc["ts_unix"] | 0U;
  return true;
}

void initLocationManager() {
  memset(&geo, 0, sizeof(GeoLocationData));
  geo.hasValidFix = false;
  geo.isStale     = true;
  strlcpy(geo.method, "IP Geolocation", sizeof(geo.method));
  strlcpy(geo.accuracyLabel, "Aproximada (Sem GPS)", sizeof(geo.accuracyLabel));
  strlcpy(geo.lastUpdateText, "Nao obtida", sizeof(geo.lastUpdateText));
  strlcpy(geo.source, "Indisponivel (Sem GPS)", sizeof(geo.source));

  if (loadGeoCacheFromFlash()) {
    logSystemEvent(EVT_SYSTEM, 0,
                   "Cache de localizacao aproximada carregado (marcado como desatualizado).",
                   "LOCATION");
  }
}

bool forceLocationLookupNow() {
  if (WiFi.status() != WL_CONNECTED) {
    geo.isStale = geo.hasValidFix;
    return false;
  }

  lastLookupAttemptMs = millis();
  triggerBlueCommBlink(180);

  WiFiClient client;
  HTTPClient http;
  http.setTimeout(3500);

  if (!http.begin(client, "http://ip-api.com/json/?fields=status,country,regionName,city,lat,lon,timezone")) {
    geo.isStale = geo.hasValidFix;
    return false;
  }

  int httpCode = http.GET();
  if (httpCode != HTTP_CODE_OK) {
    http.end();
    geo.isStale = geo.hasValidFix;
    return false;
  }

  String payload = http.getString();
  http.end();

  JsonDocument doc;
  if (deserializeJson(doc, payload) != DeserializationError::Ok) {
    geo.isStale = geo.hasValidFix;
    return false;
  }

  if (String(doc["status"] | "") != "success") {
    geo.isStale = geo.hasValidFix;
    return false;
  }

  strlcpy(geo.country,  doc["country"]    | "Desconhecido", sizeof(geo.country));
  strlcpy(geo.region,   doc["regionName"] | "Desconhecida", sizeof(geo.region));
  strlcpy(geo.city,     doc["city"]       | "Desconhecida", sizeof(geo.city));
  strlcpy(geo.timezone, doc["timezone"]   | "UTC",          sizeof(geo.timezone));
  geo.latitude  = doc["lat"] | 0.0f;
  geo.longitude = doc["lon"] | 0.0f;

  strlcpy(geo.placeName, geo.city, sizeof(geo.placeName));
  resolveReversePlaceName(geo.latitude, geo.longitude, geo.placeName, sizeof(geo.placeName));

  strlcpy(geo.method, "IP + Geocodificacao Reversa", sizeof(geo.method));
  strlcpy(geo.accuracyLabel, "Aproximada (IP)", sizeof(geo.accuracyLabel));
  strlcpy(geo.source, "ip-api.com (Estimativa por IP)", sizeof(geo.source));
  strlcpy(geo.lastUpdateText, formatCurrentDateTimeOrUptime().c_str(), sizeof(geo.lastUpdateText));

  geo.hasValidFix    = true;
  geo.isStale        = false;
  geo.lastUpdateMillis = millis();

  time_t nowEpoch = 0;
  if (ntpSynced) {
    time(&nowEpoch);
  }
  geo.lastUpdateUnix = (nowEpoch > 1700000000) ? (uint32_t)nowEpoch : 0U;

  saveGeoCacheToFlash();
  logSystemEvent(EVT_SYSTEM, 0,
                 "Localizacao aproximada por IP atualizada.",
                 "LOCATION");
  return true;
}

void updateLocationNonBlocking() {
  unsigned long now = millis();

  if (WiFi.status() != WL_CONNECTED) {
    if (geo.hasValidFix) {
      geo.isStale = true;
    }
    return;
  }

  bool neverTried = (lastLookupAttemptMs == 0);
  unsigned long elapsed = now - lastLookupAttemptMs;
  unsigned long threshold = geo.hasValidFix ? GEO_REFRESH_INTERVAL_MS : GEO_RETRY_INTERVAL_MS;

  if (neverTried || elapsed >= threshold) {
    forceLocationLookupNow();
  }
}

const GeoLocationData& getLocationData() {
  return geo;
}

uint32_t getLocationAgeSeconds() {
  if (!geo.hasValidFix) return 0;
  unsigned long now = millis();
  if (geo.lastUpdateMillis > 0 && now >= geo.lastUpdateMillis) {
    return (uint32_t)((now - geo.lastUpdateMillis) / 1000UL);
  }
  return 0;
}
