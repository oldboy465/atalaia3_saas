#ifndef REPORT_MANAGER_H
#define REPORT_MANAGER_H

#include "Config.h"

// ============================================================================
// GERADOR DE RELATÓRIOS ESPECIALIZADOS (12 TIPOS E 4 FORMATOS/DETALHAMENTO)
// ============================================================================

enum ReportTopic {
  RPT_CLIMATE = 1,
  RPT_AIR_QUALITY,
  RPT_STATISTICS,
  RPT_ESP32_HEALTH,
  RPT_CPU_TEMP,
  RPT_MEMORY,
  RPT_CONNECTIVITY,
  RPT_LOCATION,
  RPT_ALARMS,
  RPT_STORAGE,
  RPT_DATA_QUALITY,
  RPT_CONSOLIDATED
};

enum ReportDetailLevel {
  RPT_SUMMARY = 0,
  RPT_FULL    = 1,
  RPT_TECH    = 2,
  RPT_DEMO    = 3
};

String generateReportHtml(ReportTopic topic, ReportDetailLevel detail = RPT_FULL, uint32_t windowSec = 3600);
String generateChartSparklineReportHtml(int chartVarIndex, uint32_t windowSec = 3600);

#endif // REPORT_MANAGER_H
