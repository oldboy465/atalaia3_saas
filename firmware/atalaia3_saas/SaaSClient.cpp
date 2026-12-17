#include "SaaSClient.h"
#include "SecurityManager.h"
#include "Sensors.h"
#include "Actuators.h"
#include "Diagnostics.h"
#include "Storage.h"
#include "LocationManager.h"
#include "EventManager.h"
#include "AtalaiaModel.h"
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

static SaaSSyncStats syncStats;
static unsigned long lastPushMs = 0;
static unsigned long backoffUntilMs = 0;
static uint8_t consecutiveFails = 0;
static uint32_t lastSyncedSeq = 0;
static uint32_t lastSyncedTiltCount = 0;
static bool lastSyncedTiltActive = false;
static uint8_t lastSyncedRisk = 0;

static const unsigned long NORMAL_SYNC_INTERVAL_MS = 10000UL;

static void executeCloudCommands(JsonArray cmds) {
  for (JsonObject cmd : cmds) {
    const char* action = cmd["action"] | "";
    if (strlen(action) == 0) continue;

    if (strcmp(action, "arm_tilt") == 0) {
      setTiltAlarmArmed(true);
    } else if (strcmp(action, "disarm_tilt") == 0) {
      setTiltAlarmArmed(false);
    } else if (strcmp(action, "mute") == 0) {
      silenceAllBuzzerNow();
    } else if (strcmp(action, "unmute") == 0) {
      clearTemporaryMute();
      setAlarmsAudioEnabled(true);
      setMasterSound(true);
    } else if (strcmp(action, "tilt_pattern") == 0) {
      int p = cmd["pattern"] | 0;
      setTiltAlarmPattern(p == 1 ? TILT_PAT_COUNTDOWN : TILT_PAT_AMBULANCE);
    } else if (strcmp(action, "test_audio") == 0) {
      const char* t = cmd["type"] | "short";
      if (strcmp(t, "ambulance") == 0) triggerAudioTest(SR_TEST_AMBULANCE, 3200);
      else if (strcmp(t, "countdown") == 0) triggerAudioTest(SR_TEST_COUNTDOWN, 3800);
      else if (strcmp(t, "gas") == 0) triggerAudioTest(SR_TEST_GAS, 2500);
      else if (strcmp(t, "long") == 0) triggerAudioTest(SR_TEST_LONG_BEEP, 900);
      else triggerAudioTest(SR_TEST_SHORT_BEEP, 350);
    } else if (strcmp(action, "led") == 0) {
      const char* color = cmd["led"] | "";
      int mode = cmd["mode"] | 0;
      uint8_t pwm = (uint8_t)constrain((int)(cmd["pwm"] | 200), 0, 255);
      if (strcmp(color, "green") == 0) setLedGreenMode((LedGreenMode)mode, pwm, sysCfg.ledGreenBlinkMs);
      else if (strcmp(color, "blue") == 0) setLedBlueMode((LedBlueMode)mode, pwm);
      else if (strcmp(color, "red") == 0) setLedRedMode((LedRedMode)mode, pwm);
      saveSystemConfig();
    } else if (strcmp(action, "calibrate_mq") == 0) {
      calibrateMq135CleanAir(1.0f);
      calibrateMq2CleanAir(1.0f);
    } else if (strcmp(action, "cal_ldr_dark") == 0) {
      calibrateLdrDark();
    } else if (strcmp(action, "cal_ldr_light") == 0) {
      calibrateLdrLight();
    } else if (strcmp(action, "servo") == 0) {
      if (cmd["sweep"].as<bool>()) {
        triggerServoSweepTest(3200);
      } else if (cmd["auto_alert"].is<bool>()) {
        setServoAutoAlertEnabled(cmd["auto_alert"].as<bool>());
        saveSystemConfig();
      } else if (cmd["trim_us"].is<int>()) {
        setServoTrimUs((int16_t)cmd["trim_us"].as<int>());
        saveSystemConfig();
      } else if (cmd["angle"].is<int>()) {
        uint8_t ang = (uint8_t)constrain(cmd["angle"].as<int>(), 0, 180);
        sysCfg.servoDefaultAngle = ang;
        setServoAngle(ang, true);
        saveSystemConfig();
      }
    } else if (strcmp(action, "beep_collect") == 0) {
      bool en = cmd["enabled"].is<bool>() ? cmd["enabled"].as<bool>() : !sysCfg.collectionBeepEnabled;
      setCollectionBeepEnabled(en);
      saveSystemConfig();
      if (en) triggerCollectionBeepNonBlocking();
    } else if (strcmp(action, "tilt_sound") == 0) {
      bool en = cmd["enabled"].is<bool>() ? cmd["enabled"].as<bool>() : !sysCfg.tiltSoundEnabled;
      setTiltSoundEnabled(en);
      saveSystemConfig();
    } else if (strcmp(action, "night_mute") == 0) {
      bool en = cmd["enabled"].is<bool>() ? cmd["enabled"].as<bool>() : !sysCfg.nightMuteEnabled;
      setNightMuteEnabled(en);
      saveSystemConfig();
    } else if (strcmp(action, "clear_storage") == 0) {
      clearRingBufferStorage(true);
    } else if (strcmp(action, "config") == 0) {
      if (cmd["gas_thresh"].is<float>()) sysCfg.gasAlertThresholdPpm = cmd["gas_thresh"].as<float>();
      if (cmd["temp_crit"].is<float>()) sysCfg.tempCriticalC = cmd["temp_crit"].as<float>();
      if (cmd["debounce_ms"].is<uint32_t>()) sysCfg.tiltDebounceMs = cmd["debounce_ms"].as<uint32_t>();
      if (cmd["collection_beep"].is<bool>()) setCollectionBeepEnabled(cmd["collection_beep"].as<bool>());
      saveSystemConfig();
    } else if (strcmp(action, "reboot") == 0) {
      syncStats.commandsExecuted++;
      logSystemEvent(EVT_SYSTEM, 1, "Reinicio remoto solicitado pelo SaaS.", "SAAS");
      flushRamBatchToFlash();
      delay(200);
      ESP.restart();
    }

    syncStats.commandsExecuted++;
    logSystemEvent(EVT_SYSTEM, 0, String("Comando SaaS executado: ") + action, "SAAS");
  }
}

void initSaaSClient() {
  memset(&syncStats, 0, sizeof(SaaSSyncStats));
  lastSyncedTiltCount = getTiltMonitorState().eventCount;
}

bool pushTelemetryToSaaSNow(bool urgentAlert) {
  if (WiFi.status() != WL_CONNECTED) {
    syncStats.cloudOnline = false;
    Serial.println("[WIFI] Desconectado — envio SaaS adiado.");
    return false;
  }

  const RuntimeSecrets& sec = getRuntimeSecrets();
  String endpoint = String(sec.saasEndpoint);
  if (sysCfg.remoteTelemetryEnabled && strlen(sysCfg.remoteEndpoint) > 8) {
    endpoint = String(sysCfg.remoteEndpoint);
  }
  if (!endpoint.startsWith("http")) return false;

  if (endpoint.startsWith("https://") && ESP.getFreeHeap() < 34000U) {
    Serial.printf("[ERROR] Heap insuficiente para TLS: %u bytes\n", ESP.getFreeHeap());
    return false;
  }

  lastPushMs = millis();
  triggerBlueCommBlink(160);
  feedSystemWatchdog();

  SystemHealth h = getSystemHealth();
  StorageDiagnostics sd = getStorageDiagnostics();
  TiltMonitorState tm = getTiltMonitorState();
  const GeoLocationData& g = getLocationData();

  JsonDocument doc;
  doc["station_id"]     = sysCfg.stationId;
  doc["firmware"]       = FIRMWARE_VERSION_STR;
  doc["session_id"]     = currentSessionId;
  doc["urgent"]         = urgentAlert;
  doc["sample_seq"]     = currentData.sample_seq;
  doc["unix_timestamp"] = currentData.unix_timestamp;
  doc["uptime_sec"]     = currentData.uptime_sec;

  doc["temperature"]    = currentData.temperature;
  doc["humidity"]       = currentData.humidity;
  doc["heat_index"]     = currentData.heat_index;
  doc["dew_point"]      = currentData.dew_point;
  doc["temp_rate_min"]  = currentData.temp_rate_minute;

  doc["mq_raw"]         = currentData.mq135_raw;
  doc["mq_voltage"]     = currentData.mq135_voltage;
  doc["mq_rs_kohm"]     = currentData.mq135_rs_kohm;
  doc["mq_ratio"]       = currentData.mq135_ratio;
  doc["mq_ppm_est"]     = currentData.mq135_ppm_est;
  doc["mq_cal"]         = sysCfg.mq135Calibrated;

  doc["mq2_raw"]        = currentData.mq2_raw;
  doc["mq2_voltage"]    = currentData.mq2_voltage;
  doc["mq2_rs_kohm"]    = currentData.mq2_rs_kohm;
  doc["mq2_ratio"]      = currentData.mq2_ratio;
  doc["mq2_ppm_est"]    = currentData.mq2_ppm_est;
  doc["mq2_cal"]        = sysCfg.mq2Calibrated;
  doc["servo_angle"]    = getServoAngle();
  doc["servo_pulse_us"] = getServoLastPulseUs();
  doc["servo_trim_us"]  = sysCfg.servoTrimUs;
  doc["servo_auto"]     = sysCfg.servoAutoAlertSweep;
  doc["ldr_raw"]        = currentData.ldr_raw;
  doc["ldr_voltage"]    = currentData.ldr_voltage;
  doc["ldr_pct"]        = currentData.ldr_pct;
  doc["ldr_lux_est"]    = currentData.ldr_lux_est;
  doc["collection_beep"]= sysCfg.collectionBeepEnabled;
  doc["tilt_sound"]     = sysCfg.tiltSoundEnabled;
  doc["night_mute"]     = sysCfg.nightMuteEnabled;

  doc["tilt_active"]    = tm.active;
  doc["tilt_logic"]     = tm.rawLogicState;
  doc["tilt_events"]    = tm.eventCount;
  doc["tilt_armed"]     = sysCfg.tiltAlarmArmed;
  doc["tilt_pattern"]   = sysCfg.tiltAlarmPattern;
  doc["buzzer_muted"]   = isBuzzerSilenced();

  doc["risk_level"]     = currentData.risk_level;
  doc["risk_name"]      = getRiskLevelName((RiskLevel)currentData.risk_level);
  doc["classifier"]     = AtalaiaModel::getStateName((ClassifierState)currentData.classifier_state);
  doc["dht_model"]      = getDhtTypeLabel();

  doc["cpu_temp"]       = h.cpuTemperature;
  doc["free_heap"]      = h.freeHeap;
  doc["wifi_rssi"]      = h.wifiRssi;
  doc["local_ip"]       = WiFi.localIP().toString();
  doc["storage_used"]   = sd.storedRecords;
  doc["storage_cap"]    = sd.capacityRecords;

  if (g.hasValidFix) {
    doc["location_place"] = g.placeName;
    doc["location_city"]  = g.city;
    doc["lat"]            = g.latitude;
    doc["lon"]            = g.longitude;
  }

  JsonArray evArr = doc["events"].to<JsonArray>();
  StructuredEvent evs[6];
  int nEv = queryEvents(evs, 6, -1, 30);
  for (int i = 0; i < nEv; i++) {
    JsonObject eo = evArr.add<JsonObject>();
    eo["id"]   = evs[i].id;
    eo["up"]   = evs[i].uptimeSec;
    eo["cat"]  = getEventCategoryName((EventCategory)evs[i].category);
    eo["sev"]  = getEventSeverityName(evs[i].severity);
    eo["src"]  = evs[i].source;
    eo["desc"] = evs[i].description;
  }

  String body;
  serializeJson(doc, body);

  HTTPClient http;
  http.setTimeout(8000);
  Serial.printf("[COLLECT] Amostra #%lu | Up=%lus | Station=%s\n",
                (unsigned long)currentData.sample_seq,
                (unsigned long)currentData.uptime_sec,
                sysCfg.stationId);
  Serial.printf("[JSON] Payload preparado (%u bytes) | LDR raw=%ld pct=%.1f\n",
                (unsigned int)body.length(),
                (long)currentData.ldr_raw,
                currentData.ldr_pct);
  Serial.printf("[HTTPS] POST -> %s\n", endpoint.c_str());
  WiFiClientSecure secClient;
  bool begun = false;

  if (endpoint.startsWith("https://")) {
    secClient.setInsecure();
    begun = http.begin(secClient, endpoint);
  } else {
    begun = http.begin(endpoint);
  }

  if (!begun) {
    syncStats.failCount++;
    syncStats.cloudOnline = false;
    return false;
  }

  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Key", sec.saasApiKey);
  http.addHeader("X-Station-Id", sysCfg.stationId);

  unsigned long t0 = millis();
  int code = http.POST(body);
  unsigned long dt = millis() - t0;
  syncStats.lastHttpCode = code;
  syncStats.lastLatencyMs = (uint32_t)dt;

  Serial.printf("[HTTP] Codigo=%d | Latencia=%lums\n", code, (unsigned long)dt);
  if (code == HTTP_CODE_OK || code == 201) {
    String resp = http.getString();
    http.end();
    feedSystemWatchdog();
    Serial.printf("[INGEST] Persistido seq=%lu (HTTP %d)\n",
                  (unsigned long)currentData.sample_seq, code);
    Serial.println("[SYNC] Sincronizacao concluida.");

    syncStats.sentCount++;
    syncStats.lastSuccessMs = millis();
    syncStats.cloudOnline = true;
    consecutiveFails = 0;
    backoffUntilMs = 0;
    lastSyncedSeq = currentData.sample_seq;

    JsonDocument rDoc;
    if (deserializeJson(rDoc, resp) == DeserializationError::Ok) {
      if (rDoc["commands"].is<JsonArray>()) {
        executeCloudCommands(rDoc["commands"].as<JsonArray>());
      }
    }
    return true;
  } else {
    String errBody = http.getString();
    if (errBody.length() > 160) errBody = errBody.substring(0, 160);
    http.end();
    feedSystemWatchdog();
    Serial.printf("[ERROR] Falha POST HTTP=%d | Detalhe=%s\n", code, errBody.c_str());
    syncStats.failCount++;
    syncStats.cloudOnline = false;
    consecutiveFails++;
    uint32_t waitMs = min((uint32_t)60000UL, (uint32_t)(3000UL * consecutiveFails));
    backoffUntilMs = millis() + waitMs;
    return false;
  }
}

void updateSaaSSyncNonBlocking() {
  if (WiFi.status() != WL_CONNECTED) {
    syncStats.cloudOnline = false;
    return;
  }

  unsigned long now = millis();
  TiltMonitorState tm = getTiltMonitorState();

  bool tiltChanged = (tm.eventCount != lastSyncedTiltCount) || (tm.active != lastSyncedTiltActive);
  bool riskChanged = (currentData.risk_level != lastSyncedRisk);

  if (tiltChanged || riskChanged) {
    lastSyncedTiltCount = tm.eventCount;
    lastSyncedTiltActive = tm.active;
    lastSyncedRisk = currentData.risk_level;
    pushTelemetryToSaaSNow(tm.active || currentData.risk_level >= RISK_ALERTA);
    return;
  }

  lastSyncedRisk = currentData.risk_level;

  if (backoffUntilMs > 0 && now < backoffUntilMs) return;

  if (currentData.sample_seq != lastSyncedSeq || (now - lastPushMs >= NORMAL_SYNC_INTERVAL_MS)) {
    pushTelemetryToSaaSNow(false);
  }
}

const SaaSSyncStats& getSaaSSyncStats() {
  return syncStats;
}
