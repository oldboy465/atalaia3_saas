import os

BASE = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware"
SRC_WEB = r"C:\Users\Cliente\Desktop\ESP32\ATALAIA3\WebInterface.cpp"

NETWORK_CPP = r'''#include "NetworkManager.h"
#include "Storage.h"
#include "Diagnostics.h"
#include "EventManager.h"
#include "Actuators.h"
#include "LocationManager.h"

const char* AP_SSID          = "atalaia3";
const char* MDNS_HOSTNAME    = "atalaia3";
const byte  DNS_PORT         = 53;
const IPAddress AP_IP(192, 168, 4, 1);
const IPAddress AP_NETMASK(255, 255, 255, 0);

bool ntpSynced = false;

static const char* NTP_SRV_1 = "pool.ntp.org";
static const char* NTP_SRV_2 = "a.st1.ntp.br";
static const long  GMT_OFFSET_SEC = -3 * 3600;
static const int   DAYLIGHT_SEC   = 0;

static ScannedWifiNetwork scanCache[20];
static int scanCacheCount = 0;

static NetAttemptRecord attemptHist[10];
static int attemptHistHead  = 0;
static int attemptHistCount = 0;

static bool wasStaConnected         = false;
static bool staConnectingInProgress = false;
static unsigned long staConnectStartMs  = 0;
static unsigned long lastReconnectTryMs = 0;
static unsigned long lastNtpTryMs       = 0;
static const unsigned long STA_CONNECT_TIMEOUT_MS = 10000UL;
static const unsigned long RECONNECT_INTERVAL_MS  = 25000UL;
static const unsigned long NTP_INTERVAL_MS        = 60000UL;

static void recordAttempt(const String& ssid, bool ok, const String& reason) {
  NetAttemptRecord& r = attemptHist[attemptHistHead];
  strlcpy(r.ssid, ssid.c_str(), sizeof(r.ssid));
  r.success   = ok;
  r.uptimeSec = millis() / 1000UL;
  strlcpy(r.reason, reason.c_str(), sizeof(r.reason));
  attemptHistHead = (attemptHistHead + 1) % 10;
  if (attemptHistCount < 10) attemptHistCount++;
}

static const char* authTypeToLabel(wifi_auth_mode_t mode) {
  switch (mode) {
    case WIFI_AUTH_OPEN:         return "ABERTA";
    case WIFI_AUTH_WEP:          return "WEP";
    case WIFI_AUTH_WPA_PSK:      return "WPA";
    case WIFI_AUTH_WPA2_PSK:     return "WPA2";
    case WIFI_AUTH_WPA_WPA2_PSK: return "WPA/WPA2";
    case WIFI_AUTH_WPA3_PSK:     return "WPA3";
    default:                     return "PROTEGIDA";
  }
}

static void beginNonBlockingSta(const String& ssid, const String& password) {
  if (ssid.length() == 0) return;
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAPConfig(AP_IP, AP_IP, AP_NETMASK);
  if (WiFi.softAPgetStationNum() == 0) {
    WiFi.softAP(AP_SSID);
  }
  if (password.length() == 0) {
    WiFi.begin(ssid.c_str());
  } else {
    WiFi.begin(ssid.c_str(), password.c_str());
  }
  staConnectingInProgress = true;
  staConnectStartMs = millis();
  lastReconnectTryMs = millis();
  diagWifiReconnects++;
}

void initNetworkManager() {
  WiFi.persistent(false);
  WiFi.setAutoReconnect(true);
  WiFi.setSleep(false);

  WiFi.mode(WIFI_AP_STA);
  WiFi.softAPConfig(AP_IP, AP_IP, AP_NETMASK);
  bool apOk = WiFi.softAP(AP_SSID);

  if (apOk) {
    dnsServer.stop();
    dnsServer.setErrorReplyCode(DNSReplyCode::NoError);
    dnsServer.start(DNS_PORT, "*", AP_IP);
    logSystemEvent(EVT_WIFI, 0, "SoftAP 'atalaia3' ativo em 192.168.4.1.", "WIFI");
  }

  SavedWifiEntry saved[MAX_SAVED_WIFI_NETWORKS];
  int nSaved = loadSavedWifiNetworks(saved, MAX_SAVED_WIFI_NETWORKS);
  if (nSaved > 0) {
    const SavedWifiEntry& lastNet = saved[nSaved - 1];
    beginNonBlockingSta(String(lastNet.ssid), String(lastNet.pass));
  }
}

int startWifiScanBlocking() {
  triggerBlueCommBlink(200);
  feedSystemWatchdog();
  int found = WiFi.scanNetworks(false, true);
  feedSystemWatchdog();
  scanCacheCount = 0;

  if (found <= 0) {
    WiFi.scanDelete();
    return 0;
  }

  int limit = min(found, 20);
  for (int i = 0; i < limit; i++) {
    String s = WiFi.SSID(i);
    if (s.length() == 0) continue;
    wifi_auth_mode_t enc = WiFi.encryptionType(i);
    ScannedWifiNetwork& item = scanCache[scanCacheCount++];
    strlcpy(item.ssid, s.c_str(), sizeof(item.ssid));
    item.rssi    = WiFi.RSSI(i);
    item.channel = (uint8_t)WiFi.channel(i);
    item.isOpen  = (enc == WIFI_AUTH_OPEN);
    strlcpy(item.authLabel, authTypeToLabel(enc), sizeof(item.authLabel));
  }

  WiFi.scanDelete();
  return scanCacheCount;
}

int getScannedNetworksCount() { return scanCacheCount; }

bool getScannedNetwork(int index, ScannedWifiNetwork& out) {
  if (index < 0 || index >= scanCacheCount) return false;
  out = scanCache[index];
  return true;
}

bool connectToWifiNetwork(const String& ssid, const String& password, bool saveCreds) {
  if (ssid.length() == 0) return false;
  triggerBlueCommBlink(250);
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAPConfig(AP_IP, AP_IP, AP_NETMASK);
  WiFi.softAP(AP_SSID);

  if (password.length() == 0) WiFi.begin(ssid.c_str());
  else WiFi.begin(ssid.c_str(), password.c_str());

  unsigned long startMs = millis();
  while (WiFi.status() != WL_CONNECTED && (millis() - startMs) < 7000UL) {
    dnsServer.processNextRequest();
    server.handleClient();
    feedSystemWatchdog();
    delay(100);
    yield();
  }

  bool ok = (WiFi.status() == WL_CONNECTED);
  staConnectingInProgress = false;

  if (ok) {
    wasStaConnected = true;
    MDNS.end();
    if (MDNS.begin(MDNS_HOSTNAME)) MDNS.addService("http", "tcp", 80);
    if (saveCreds) {
      addOrUpdateSavedWifiNetwork(ssid, password, password.length() == 0, WiFi.RSSI(), (uint8_t)WiFi.channel());
    }
    recordAttempt(ssid, true, "Conectado");
    logSystemEvent(EVT_WIFI, 0, "Conectado a rede STA '" + ssid + "'.", "WIFI");
    syncTimeWithNtpNow();
    forceLocationLookupNow();
  } else {
    diagWifiFails++;
    recordAttempt(ssid, false, "Timeout/Credenciais");
  }
  return ok;
}

bool forgetWifiNetwork(const String& ssid) {
  bool ok = removeSavedWifiNetwork(ssid);
  if (ok && WiFi.SSID() == ssid) WiFi.disconnect(false);
  return ok;
}

int getNetAttemptHistory(NetAttemptRecord* outList, int maxItems) {
  if (!outList || maxItems <= 0 || attemptHistCount == 0) return 0;
  int n = min(attemptHistCount, maxItems);
  for (int i = 0; i < n; i++) {
    int idx = (attemptHistHead - 1 - i + 10) % 10;
    outList[i] = attemptHist[idx];
  }
  return n;
}

void syncTimeWithNtpNow() {
  if (WiFi.status() != WL_CONNECTED) return;
  lastNtpTryMs = millis();
  triggerBlueCommBlink(160);
  configTime(GMT_OFFSET_SEC, DAYLIGHT_SEC, NTP_SRV_1, NTP_SRV_2);
  struct tm tmInfo;
  if (getLocalTime(&tmInfo, 1500)) {
    ntpSynced = true;
    logSystemEvent(EVT_WIFI, 0, "Relogio sincronizado via NTP.", "NTP");
  }
}

bool isInternetAvailable() { return (WiFi.status() == WL_CONNECTED && ntpSynced); }

String formatCurrentDateTimeOrUptime() {
  struct tm tmInfo;
  if (ntpSynced && getLocalTime(&tmInfo, 10)) {
    char buf[32];
    snprintf(buf, sizeof(buf), "%02d/%02d/%04d %02d:%02d:%02d UTC-3",
             tmInfo.tm_mday, tmInfo.tm_mon + 1, tmInfo.tm_year + 1900,
             tmInfo.tm_hour, tmInfo.tm_min, tmInfo.tm_sec);
    return String(buf);
  }
  uint32_t s = millis() / 1000UL;
  char upBuf[32];
  snprintf(upBuf, sizeof(upBuf), "UPTIME %02lu:%02lu:%02lu (SEM NTP)",
           s / 3600UL, (s % 3600UL) / 60UL, s % 60UL);
  return String(upBuf);
}

void postTelemetryIfConfigured() {}

void updateNetworkNonBlocking() {
  unsigned long now = millis();
  dnsServer.processNextRequest();

  bool connectedNow = (WiFi.status() == WL_CONNECTED);
  if (connectedNow) {
    staConnectingInProgress = false;
    if (!wasStaConnected) {
      wasStaConnected = true;
      MDNS.end();
      if (MDNS.begin(MDNS_HOSTNAME)) MDNS.addService("http", "tcp", 80);
      logSystemEvent(EVT_WIFI, 0, "Conexao Wi-Fi STA estabelecida.", "WIFI");
      syncTimeWithNtpNow();
      updateLocationNonBlocking();
    }
  } else {
    if (wasStaConnected) {
      wasStaConnected = false;
      ntpSynced = false;
      logSystemEvent(EVT_WIFI, 1, "Conexao Wi-Fi STA perdida.", "WIFI");
    }
    if (staConnectingInProgress && (now - staConnectStartMs >= STA_CONNECT_TIMEOUT_MS)) {
      staConnectingInProgress = false;
      diagWifiFails++;
    }
  }

  if (!connectedNow && !staConnectingInProgress) {
    SavedWifiEntry saved[MAX_SAVED_WIFI_NETWORKS];
    int nSaved = loadSavedWifiNetworks(saved, MAX_SAVED_WIFI_NETWORKS);
    if (nSaved > 0 && (now - lastReconnectTryMs >= RECONNECT_INTERVAL_MS)) {
      const SavedWifiEntry& target = saved[nSaved - 1];
      beginNonBlockingSta(String(target.ssid), String(target.pass));
    }
  } else if (connectedNow) {
    if (!ntpSynced && (now - lastNtpTryMs >= NTP_INTERVAL_MS)) syncTimeWithNtpNow();
    updateLocationNonBlocking();
  }
}
'''

INO_FILE = r'''#include "Config.h"
#include "AtalaiaModel.h"
#include "Actuators.h"
#include "Diagnostics.h"
#include "EventManager.h"
#include "SecurityManager.h"
#include "PrivacyManager.h"
#include "Storage.h"
#include "LocationManager.h"
#include "Sensors.h"
#include "NetworkManager.h"
#include "DataAnalytics.h"
#include "DataExporter.h"
#include "ReportManager.h"
#include "SaaSClient.h"
#include "WebInterface.h"

WebServer     server(80);
DNSServer     dnsServer;
SystemConfig  sysCfg;
SensorData    currentData;
RingMeta      ringMeta;
uint32_t      currentSessionId = 0;

unsigned long lastSampleTime   = 0;

void setup() {
  Serial.begin(115200);
  delay(350);

  Serial.println("\n=========================================================");
  Serial.println("   ATALAIA 3 — V6.0 SAAS EDITION (VERCEL + PIGGYBACK)");
  Serial.println("=========================================================");

  memset(&sysCfg, 0, sizeof(SystemConfig));
  memset(&currentData, 0, sizeof(SensorData));
  memset(&ringMeta, 0, sizeof(RingMeta));

  currentSessionId = esp_random();
  if (currentSessionId == 0) currentSessionId = 0x6A300001UL;

  initStorageSystem();
  loadSystemConfig();
  loadMetadata();
  incrementBootCounter();

  initEventManager();
  initSecurityManager();
  setPrivacyMode((PrivacyMode)sysCfg.privacyMode);

  initDiagnostics();
  feedSystemWatchdog();

  actuatorsInit();
  initSensors();
  feedSystemWatchdog();

  initNetworkManager();
  feedSystemWatchdog();

  initLocationManager();
  initWebInterface();
  initSaaSClient();
  feedSystemWatchdog();

  lastSampleTime = millis();
  executePeriodicSampling10s();

  logSystemEvent(EVT_SYSTEM, 0, "Atalaia 3 v6.0 SaaS inicializado.", "BOOT");
  Serial.printf("[BOOT] PRONTO! Heap livre: %u bytes | AP IP: %s\n",
                ESP.getFreeHeap(), WiFi.softAPIP().toString().c_str());
}

void loop() {
  unsigned long now = millis();

  feedSystemWatchdog();
  processSerialProvisioning();

  updateFastTiltMonitorNonBlocking();
  updateActuatorsNonBlocking();

  if ((now - lastSampleTime) >= SAMPLE_INTERVAL_MS) {
    lastSampleTime = now;
    executePeriodicSampling10s();
    feedSystemWatchdog();
  }

  updateNetworkNonBlocking();
  feedSystemWatchdog();

  handleWebInterfaceNonBlocking();
  updateSaaSSyncNonBlocking();

  yield();
}
'''

os.makedirs(BASE, exist_ok=True)
with open(os.path.join(BASE, "NetworkManager.cpp"), "w", encoding="utf-8") as f:
    f.write(NETWORK_CPP.lstrip("\n"))

with open(os.path.join(BASE, "atalaia3_saas.ino"), "w", encoding="utf-8") as f:
    f.write(INO_FILE.lstrip("\n"))

with open(SRC_WEB, "r", encoding="utf-8") as f:
    web_code = f.read()

assert '#include "AtalaiaModel.h"' in web_code, "Include AtalaiaModel.h ausente"
web_code = web_code.replace('#include "AtalaiaModel.h"', '#include "AtalaiaModel.h"\n#include "SaaSClient.h"')

saas_tel = '''  const SaaSSyncStats& ss = getSaaSSyncStats();
  doc["saas_online"]    = ss.cloudOnline;
  doc["saas_sent"]      = ss.sentCount;
  doc["saas_fails"]     = ss.failCount;
  doc["saas_latency_ms"]= ss.lastLatencyMs;
  doc["saas_cmds"]      = ss.commandsExecuted;
  doc["saas_http_code"] = ss.lastHttpCode;
'''
assert 'doc["sta_connected"]  = h.staConnected;' in web_code, "Bloco sta_connected ausente"
web_code = web_code.replace('doc["sta_connected"]  = h.staConnected;', saas_tel + '  doc["sta_connected"]  = h.staConnected;')

saas_cfg = '''  if (server.hasArg("saas_ep") && server.hasArg("saas_key")) {
    updateSaasCredentials(server.arg("saas_ep"), server.arg("saas_key"));
  }
'''
assert '  saveSystemConfig();' in web_code, "Bloco saveSystemConfig ausente"
web_code = web_code.replace('  saveSystemConfig();', saas_cfg + '  saveSystemConfig();', 1)

with open(os.path.join(BASE, "WebInterface.cpp"), "w", encoding="utf-8") as f:
    f.write(web_code)

print("[OK] NetworkManager.cpp, WebInterface.cpp e atalaia3_saas.ino gravados com sucesso.")