#ifndef DATA_EXPORTER_H
#define DATA_EXPORTER_H

#include "Config.h"

// ============================================================================
// EXPORTADOR DE DADOS (JSON, CSV COM SEPARADOR CONFIGURÁVEL E BASE PARA XLSX)
// ============================================================================

struct ExportSummaryMeta {
  String stationId;
  String firmwareVersion;
  uint32_t sessionId;
  String generatedAt;
  uint32_t samplesExported;
  uint32_t ringCapacity;
  uint32_t totalStored;
  uint32_t validSamples;
  uint32_t invalidSamples;
  String privacyMode;
};

void streamJsonExportToHttp(uint32_t windowSeconds = 0, int maxRecords = 250);
void streamCsvExportToHttp(uint32_t windowSeconds = 0, int maxRecords = 500, char separator = 0);

String buildJsonExportString(int maxRecords = 40);
String buildCsvExportString(int maxRecords = 250, char separator = 0);

#endif // DATA_EXPORTER_H
