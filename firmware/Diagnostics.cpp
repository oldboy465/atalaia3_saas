#include "Diagnostics.h"
#include "EventManager.h"
#include "Sensors.h"
#include <LittleFS.h>
#include <esp_heap_caps.h>

#ifdef __cplusplus
extern "C" {
#endif
uint8_t temprature_sens_read();
#ifdef __cplusplus
}
#endif

static esp_reset_reason_t bootResetReason = ESP_RST_UNKNOWN;
static bool wdtInitialized = false;

uint32_t diagWifiFails         = 0;
uint32_t diagWifiReconnects    = 0;
uint32_t diagDhtErrors         = 0;
uint32_t diagTgSent            = 0;
uint32_t diagTgReceived        = 0;
uint32_t diagTgFails           = 0;
unsigned long diagTgLastCommMs = 0;
uint32_t diagTgAvgLatencyMs    = 0;
bool     diagTgApiOk           = false;

void initDiagnostics() {
  bootResetReason = esp_reset_reason();
  String reasonStr = getResetReasonDescription(bootResetReason);

#if defined(ESP_ARDUINO_VERSION_VAL) && (ESP_ARDUINO_VERSION >= ESP_ARDUINO_VERSION_VAL(3, 0, 0))
  esp_task_wdt_config_t twdt_config = {
    .timeout_ms = 20000,
    .idle_core_mask = 0,
    .trigger_panic = false
  };
  esp_err_t err = esp_task_wdt_init(&twdt_config);
  if (err == ESP_ERR_INVALID_STATE) {
    err = esp_task_wdt_reconfigure(&twdt_config);
  }
  if (err == ESP_OK) {
    esp_task_wdt_add(NULL);
    wdtInitialized = true;
  }
#else
  if (esp_task_wdt_init(20, false) == ESP_OK) {
    esp_task_wdt_add(NULL);
    wdtInitialized = true;
  }
#endif

  Serial.println("[DIAG] ===================================================");
  Serial.printf("[DIAG] Estacao: %s | Firmware: %s\n", sysCfg.stationId, FIRMWARE_VERSION_STR);
  Serial.printf("[DIAG] Causa do Reset: %s (Codigo %d)\n", reasonStr.c_str(), (int)bootResetReason);
  Serial.printf("[DIAG] CPU: %u MHz | Flash: %u KB | Heap: %u Bytes\n",
                ESP.getCpuFreqMHz(), ESP.getFlashChipSize() / 1024, ESP.getFreeHeap());
  Serial.println("[DIAG] ===================================================");

  uint8_t sev = (bootResetReason == ESP_RST_PANIC ||
                 bootResetReason == ESP_RST_TASK_WDT ||
                 bootResetReason == ESP_RST_INT_WDT ||
                 bootResetReason == ESP_RST_BROWNOUT) ? 2 : 0;

  logSystemEvent(EVT_BOOT, sev,
                 "Boot #" + String(ringMeta.boot_count) + " | Causa: " + reasonStr,
                 "DIAGNOSTICS");
}

void feedSystemWatchdog() {
  if (wdtInitialized) {
    esp_task_wdt_reset();
  }
}

String getResetReasonDescription(esp_reset_reason_t reason) {
  switch (reason) {
    case ESP_RST_POWERON:   return "Power-on / Energizacao a frio";
    case ESP_RST_EXT:       return "Reset externo via pino EN";
    case ESP_RST_SW:        return "Reinicio controlado por software";
    case ESP_RST_PANIC:     return "Excecao de kernel / Guru Meditation";
    case ESP_RST_INT_WDT:   return "Watchdog de interrupcao (IWDT)";
    case ESP_RST_TASK_WDT:  return "Watchdog de tarefa bloqueada (TWDT)";
    case ESP_RST_WDT:       return "Watchdog geral de hardware";
    case ESP_RST_DEEPSLEEP: return "Retorno de Deep-Sleep";
    case ESP_RST_BROWNOUT:  return "Queda de tensao / Brownout";
    case ESP_RST_SDIO:      return "Reset via interface SDIO";
    default:                return "Causa nao determinada";
  }
}

uint8_t calculateSignalQuality(int8_t rssi) {
  if (rssi <= -100 || rssi >= 0) return 0;
  if (rssi >= -50) return 100;
  return (uint8_t)(2 * (rssi + 100));
}

String getSignalQualityLabel(uint8_t qualityPct) {
  if (qualityPct >= 80) return "Excelente";
  if (qualityPct >= 60) return "Bom";
  if (qualityPct >= 40) return "Regular";
  if (qualityPct > 0)   return "Fraco";
  return "Sem Sinal";
}

SystemHealth getSystemHealth() {
  SystemHealth h;
  unsigned long now = millis();

  h.cpuFreqMHz     = ESP.getCpuFreqMHz();
  h.uptimeSeconds  = now / 1000UL;
  h.resetCode      = bootResetReason;
  h.resetReason    = getResetReasonDescription(bootResetReason);
  h.bootCount      = ringMeta.boot_count;
  h.watchdogActive = wdtInitialized;

#if defined(ESP_ARDUINO_VERSION_VAL) && (ESP_ARDUINO_VERSION >= ESP_ARDUINO_VERSION_VAL(3, 0, 0))
  h.cpuTemperature = temperatureRead();
#else
  h.cpuTemperature = (temprature_sens_read() - 32.0f) / 1.8f;
#endif

  h.freeHeap      = ESP.getFreeHeap();
  h.minFreeHeap   = ESP.getMinFreeHeap();
  h.maxAllocHeap  = ESP.getMaxAllocHeap();
  if (h.freeHeap > 0) {
    float ratio = (float)h.maxAllocHeap / (float)h.freeHeap;
    if (ratio > 1.0f) ratio = 1.0f;
    h.heapFragmentation = (uint8_t)((1.0f - ratio) * 100.0f);
  } else {
    h.heapFragmentation = 100;
  }

  h.psramTotal    = ESP.getPsramSize();
  h.psramFree     = ESP.getFreePsram();
  h.flashChipSize = ESP.getFlashChipSize();
  h.fsTotalBytes  = LittleFS.totalBytes();
  h.fsUsedBytes   = LittleFS.usedBytes();
  h.fsFreeBytes   = (h.fsTotalBytes >= h.fsUsedBytes) ? (h.fsTotalBytes - h.fsUsedBytes) : 0;

  h.staConnected          = (WiFi.status() == WL_CONNECTED);
  h.wifiRssi              = h.staConnected ? WiFi.RSSI() : 0;
  h.wifiSignalQuality     = calculateSignalQuality(h.wifiRssi);
  h.apActive              = ((WiFi.getMode() & WIFI_AP) != 0);
  h.apClientsCount        = h.apActive ? WiFi.softAPgetStationNum() : 0;
  h.wifiConnectFails      = diagWifiFails;
  h.wifiReconnectAttempts = diagWifiReconnects;

  h.dhtState             = currentData.dht_state;
  h.mqState              = currentData.mq_state;
  h.tiltState            = currentData.tilt_state;
  h.invalidSamplesTotal  = ringMeta.invalid_count;
  h.msSinceLastSample    = (now >= lastSampleTime) ? (now - lastSampleTime) : 0;
  h.dhtAccumulatedErrors = diagDhtErrors;
  h.mqWarmupElapsedSec   = now / 1000UL;
  h.mqWarmupTargetSec    = sysCfg.warmupDurationMs / 1000UL;
  h.mqWarmupDone         = (now >= sysCfg.warmupDurationMs);

  h.tgSentCount      = diagTgSent;
  h.tgFailCount      = diagTgFails;
  h.tgReceivedCount  = diagTgReceived;
  h.tgLastCommSecAgo = (diagTgLastCommMs > 0) ? ((now - diagTgLastCommMs) / 1000UL) : 0;
  h.tgAvgResponseMs  = diagTgAvgLatencyMs;
  h.tgApiReachable   = diagTgApiOk;

  return h;
}
