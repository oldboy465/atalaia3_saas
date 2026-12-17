#include "Config.h"
#include <esp_wifi.h>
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
  WiFi.setSleep(false);
  esp_wifi_set_ps(WIFI_PS_NONE);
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
  updateFastOfflineTelemetryNonBlocking();
  updateActuatorsNonBlocking();

  if ((now - lastSampleTime) >= SAMPLE_INTERVAL_MS) {
    lastSampleTime = now;
    executePeriodicSampling10s();
    updateActuatorsNonBlocking();
    feedSystemWatchdog();
  }

  updateNetworkNonBlocking();
  feedSystemWatchdog();

  handleWebInterfaceNonBlocking();
  updateActuatorsNonBlocking();
  updateSaaSSyncNonBlocking();
  updateActuatorsNonBlocking();

  yield();
}
