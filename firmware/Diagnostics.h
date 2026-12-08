#ifndef DIAGNOSTICS_H
#define DIAGNOSTICS_H

#include "Config.h"
#include <esp_system.h>
#include <esp_task_wdt.h>

// ============================================================================
// TELEMETRIA INTERNA COMPLETA DO SOFWARE E HARDWARE ESP32 DEVKIT V1
// ============================================================================
struct SystemHealth {
  // Processador
  uint32_t cpuFreqMHz;
  float    cpuTemperature;
  uint32_t uptimeSeconds;
  esp_reset_reason_t resetCode;
  String   resetReason;
  uint32_t bootCount;
  bool     watchdogActive;

  // Memória & Flash
  uint32_t freeHeap;
  uint32_t minFreeHeap;
  uint32_t maxAllocHeap;
  uint8_t  heapFragmentation;
  uint32_t psramTotal;
  uint32_t psramFree;
  uint32_t flashChipSize;
  uint32_t fsTotalBytes;
  uint32_t fsUsedBytes;
  uint32_t fsFreeBytes;

  // Rede
  int8_t   wifiRssi;
  uint8_t  wifiSignalQuality;
  bool     staConnected;
  bool     apActive;
  uint8_t  apClientsCount;
  uint32_t wifiConnectFails;
  uint32_t wifiReconnectAttempts;

  // Sensores
  uint8_t  dhtState;
  uint8_t  mqState;
  uint8_t  tiltState;
  uint32_t invalidSamplesTotal;
  uint32_t msSinceLastSample;
  uint32_t dhtAccumulatedErrors;
  uint32_t mqWarmupElapsedSec;
  uint32_t mqWarmupTargetSec;
  bool     mqWarmupDone;

  // Telegram
  uint32_t tgSentCount;
  uint32_t tgFailCount;
  uint32_t tgReceivedCount;
  uint32_t tgLastCommSecAgo;
  uint32_t tgAvgResponseMs;
  bool     tgApiReachable;
};

void initDiagnostics();
void feedSystemWatchdog();
SystemHealth getSystemHealth();
String getResetReasonDescription(esp_reset_reason_t reason);
uint8_t calculateSignalQuality(int8_t rssi);
String getSignalQualityLabel(uint8_t qualityPct);

extern uint32_t diagWifiFails;
extern uint32_t diagWifiReconnects;
extern uint32_t diagDhtErrors;
extern uint32_t diagTgSent;
extern uint32_t diagTgReceived;
extern uint32_t diagTgFails;
extern unsigned long diagTgLastCommMs;
extern uint32_t diagTgAvgLatencyMs;
extern bool     diagTgApiOk;

#endif // DIAGNOSTICS_H
