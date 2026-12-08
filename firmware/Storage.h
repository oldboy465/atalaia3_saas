#ifndef STORAGE_H
#define STORAGE_H

#include "Config.h"
#include <LittleFS.h>
#include <ArduinoJson.h>

// ============================================================================
// PERSISTÊNCIA BINÁRIA (4.320 AMOSTRAS = 12h @ 10s), CONFIGURAÇÕES E CONTADORES
// ============================================================================

struct SavedWifiEntry {
  char    ssid[33];
  char    pass[65];
  bool    isOpen;
  int8_t  lastRssi;
  uint8_t channel;
};

struct StorageDiagnostics {
  bool     mounted;
  uint32_t totalBytes;
  uint32_t usedBytes;
  uint32_t freeBytes;
  uint32_t capacityRecords;
  uint32_t storedRecords;
  uint32_t headIndex;
  uint32_t nextSeq;
  uint32_t validCount;
  uint32_t invalidCount;
  uint32_t exportCount;
  uint32_t clearCount;
  uint32_t bootCount;
  uint32_t lastExportTs;
  uint32_t flashWriteFlushes;
  uint32_t flashWriteErrors;
  uint32_t crcRecoveries;
  bool     metaCrcValid;
};

bool initStorageSystem();
void loadSystemConfig();
bool saveSystemConfig();
void resetSystemConfigToDefaults();

void loadMetadata();
bool saveMetadata();
void incrementBootCounter();

// Ring Buffer circular FIFO de 4.320 amostras (12h @ 10s) com lote em RAM e CRC-16/CRC-32
void appendSampleToStorage(const SensorData& sample);
void flushRamBatchToFlash();
int  readRecentSamples(SensorData* outArray, int maxSamples);
int  readSamplesInWindow(SensorData* outArray, int maxSamples, uint32_t windowSeconds);
bool clearRingBufferStorage(bool recordClearEvent = true);
void recordExportOperation();

// Redes Wi-Fi salvas (até MAX_SAVED_WIFI_NETWORKS)
int  loadSavedWifiNetworks(SavedWifiEntry* outList, int maxEntries);
bool addOrUpdateSavedWifiNetwork(const String& ssid, const String& pass, bool isOpen, int8_t rssi, uint8_t ch);
bool removeSavedWifiNetwork(const String& ssid);
bool clearAllSavedWifiNetworks();

// Integridade e diagnóstico
uint16_t computeSampleCrc16(const SensorData& s);
bool     verifySampleIntegrity(const SensorData& s);
uint32_t computeMetaCrc32(const RingMeta& m);
StorageDiagnostics getStorageDiagnostics();

#endif // STORAGE_H
