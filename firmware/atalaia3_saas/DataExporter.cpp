#include "DataExporter.h"
#include "SecurityManager.h"
#include "Storage.h"
#include "EventManager.h"
#include "Diagnostics.h"
#include "PrivacyManager.h"
#include "NetworkManager.h"
#include "AtalaiaModel.h"
#include "Actuators.h"
#include <math.h>
#include <stdlib.h>

static char resolveSeparator(char customSep) {
  if (customSep == ',' || customSep == ';' || customSep == '\t') return customSep;
  return (sysCfg.csvSeparator != '\0') ? sysCfg.csvSeparator : ';';
}

void streamJsonExportToHttp(uint32_t windowSeconds, int maxRecords) {
  int cap = constrain(maxRecords, 1, 250);
  SensorData* buf = (SensorData*)malloc(sizeof(SensorData) * cap);
  int n = 0;
  if (buf) {
    n = (windowSeconds > 0) ? readSamplesInWindow(buf, cap, windowSeconds)
                            : readRecentSamples(buf, cap);
  }

  triggerBlueExportPulse(350);
  recordExportOperation();

  StorageDiagnostics sd = getStorageDiagnostics();
  SystemHealth sh = getSystemHealth();

  server.setContentLength(CONTENT_LENGTH_UNKNOWN);
  server.sendHeader("Content-Type", "application/json; charset=utf-8");
  server.sendHeader("Content-Disposition", "attachment; filename=\"atalaia3_export.json\"");
  server.sendHeader("Cache-Control", "no-store");
  server.send(200);

  String head = "{";
  head += "\"station_id\":\"" + sanitizeTextInput(String(sysCfg.stationId), 24) + "\",";
  head += "\"firmware\":\"" + String(FIRMWARE_VERSION_STR) + "\",";
  head += "\"session_id\":" + String(currentSessionId) + ",";
  head += "\"timestamp\":\"" + formatCurrentDateTimeOrUptime() + "\",";
  head += "\"privacy_mode\":\"" + String(getPrivacyModeLabel(getPrivacyMode())) + "\",";
  head += "\"quality\":{\"valid\":" + String(sd.validCount) + ",\"invalid\":" + String(sd.invalidCount) + "},";
  head += "\"storage\":{\"capacity\":" + String(sd.capacityRecords) + ",\"stored\":" + String(sd.storedRecords) + "},";
  head += "\"health\":{\"uptime_sec\":" + String(sh.uptimeSeconds) + ",\"free_heap\":" + String(sh.freeHeap) + "},";
  head += "\"samples\":[";
  server.sendContent(head);

  if (buf && n > 0) {
    for (int i = 0; i < n; i++) {
      const SensorData& s = buf[i];
      String row = "{";
      row += "\"seq\":" + String(s.sample_seq) + ",";
      row += "\"sess\":" + String(s.session_id) + ",";
      row += "\"ts_utc\":" + String(s.unix_timestamp) + ",";
      row += "\"up\":" + String(s.uptime_sec) + ",";
      row += "\"t\":" + String(s.temperature, 2) + ",";
      row += "\"h\":" + String(s.humidity, 2) + ",";
      row += "\"hi\":" + String(s.heat_index, 2) + ",";
      row += "\"dp\":" + String(s.dew_point, 2) + ",";
      row += "\"dt_min\":" + String(s.temp_rate_minute, 3) + ",";
      row += "\"mq_raw\":" + String(s.mq135_raw) + ",";
      row += "\"mq_v\":" + String(s.mq135_voltage, 3) + ",";
      row += "\"mq_rs\":" + String(s.mq135_rs_kohm, 2) + ",";
      row += "\"mq_ratio\":" + String(s.mq135_ratio, 3) + ",";
      row += "\"mq_est\":" + String(s.mq135_ppm_est, 1) + ",";
      row += "\"mq2_ratio\":" + String(s.mq2_ratio, 3) + ",";
      row += "\"mq2_est\":" + String(s.mq2_ppm_est, 1) + ",";
      row += "\"ldr_raw\":" + String(s.ldr_raw) + ",";
      row += "\"ldr_pct\":" + String(s.ldr_pct, 1) + ",";
      row += "\"cpu_t\":" + String(s.cpu_temp, 1) + ",";
      row += "\"heap\":" + String(s.free_heap) + ",";
      row += "\"rssi\":" + String(s.wifi_rssi) + ",";
      row += "\"tilt\":" + String(s.tilt_state) + ",";
      row += "\"risk\":" + String(s.risk_level) + ",";
      row += "\"cls\":" + String(s.classifier_state) + ",";
      row += "\"qual\":" + String(s.data_quality);
      row += (i < n - 1) ? "}," : "}";
      server.sendContent(row);
      feedSystemWatchdog();
      yield();
    }
  }

  if (buf) free(buf);

  StructuredEvent evts[25];
  int evCount = queryEvents(evts, 25, -1, 0);
  server.sendContent("],\"events\":[");
  for (int i = 0; i < evCount; i++) {
    String eStr = "{";
    eStr += "\"id\":" + String(evts[i].id) + ",";
    eStr += "\"up\":" + String(evts[i].uptimeSec) + ",";
    eStr += "\"cat\":\"" + String(getEventCategoryName((EventCategory)evts[i].category)) + "\",";
    eStr += "\"sev\":\"" + String(getEventSeverityName(evts[i].severity)) + "\",";
    eStr += "\"src\":\"" + String(evts[i].source) + "\",";
    eStr += "\"desc\":\"" + sanitizeTextInput(String(evts[i].description), 96) + "\"";
    eStr += (i < evCount - 1) ? "}," : "}";
    server.sendContent(eStr);
  }

  server.sendContent("]}");
  server.sendContent("");
}

void streamCsvExportToHttp(uint32_t windowSeconds, int maxRecords, char separator) {
  char sep = resolveSeparator(separator);
  int cap = constrain(maxRecords, 1, 500);
  SensorData* buf = (SensorData*)malloc(sizeof(SensorData) * cap);
  int n = 0;
  if (buf) {
    n = (windowSeconds > 0) ? readSamplesInWindow(buf, cap, windowSeconds)
                            : readRecentSamples(buf, cap);
  }

  triggerBlueExportPulse(350);
  recordExportOperation();

  server.setContentLength(CONTENT_LENGTH_UNKNOWN);
  server.sendHeader("Content-Type", "text/csv; charset=utf-8");
  server.sendHeader("Content-Disposition", "attachment; filename=\"atalaia3_dados.csv\"");
  server.sendHeader("Cache-Control", "no-store");
  server.send(200);

  server.sendContent("\xEF\xBB\xBF");

  String header = "seq" + String(sep) +
                  "session_id" + String(sep) +
                  "unix_utc" + String(sep) +
                  "uptime_sec" + String(sep) +
                  "temp_c" + String(sep) +
                  "humidity_pct" + String(sep) +
                  "heat_index_c" + String(sep) +
                  "dew_point_c" + String(sep) +
                  "temp_rate_c_min" + String(sep) +
                  "mq135_raw" + String(sep) +
                  "mq135_v_pin" + String(sep) +
                  "mq135_rs_kohm" + String(sep) +
                  "mq135_ratio" + String(sep) +
                  "mq135_est_ppm" + String(sep) +
                  "tilt_state" + String(sep) +
                  "risk_level" + String(sep) +
                  "classifier_state" + String(sep) +
                  "data_quality" + String(sep) +
                  "cpu_temp_c" + String(sep) +
                  "free_heap_bytes" + String(sep) +
                  "wifi_rssi_dbm\n";
  server.sendContent(header);

  if (buf && n > 0) {
    for (int i = 0; i < n; i++) {
      const SensorData& s = buf[i];
      String line = String(s.sample_seq) + sep +
                    String(s.session_id) + sep +
                    String(s.unix_timestamp) + sep +
                    String(s.uptime_sec) + sep +
                    String(s.temperature, 2) + sep +
                    String(s.humidity, 2) + sep +
                    String(s.heat_index, 2) + sep +
                    String(s.dew_point, 2) + sep +
                    String(s.temp_rate_minute, 3) + sep +
                    String(s.mq135_raw) + sep +
                    String(s.mq135_voltage, 3) + sep +
                    String(s.mq135_rs_kohm, 2) + sep +
                    String(s.mq135_ratio, 3) + sep +
                    String(s.mq135_ppm_est, 1) + sep +
                    String(s.tilt_state) + sep +
                    String(s.risk_level) + sep +
                    String(s.classifier_state) + sep +
                    String(s.data_quality) + sep +
                    String(s.cpu_temp, 1) + sep +
                    String(s.free_heap) + sep +
                    String(s.wifi_rssi) + "\n";
      server.sendContent(line);
      feedSystemWatchdog();
      yield();
    }
  }

  if (buf) free(buf);
  server.sendContent("");
}

String buildJsonExportString(int maxRecords) {
  int cap = constrain(maxRecords, 1, 40);
  SensorData* buf = (SensorData*)malloc(sizeof(SensorData) * cap);
  int n = buf ? readRecentSamples(buf, cap) : 0;

  recordExportOperation();
  JsonDocument doc;
  doc["station"]   = sysCfg.stationId;
  doc["session"]   = currentSessionId;
  doc["generated"] = formatCurrentDateTimeOrUptime();
  doc["count"]     = n;
  JsonArray arr = doc["samples"].to<JsonArray>();

  if (buf && n > 0) {
    for (int i = 0; i < n; i++) {
      JsonObject o = arr.add<JsonObject>();
      o["seq"]  = buf[i].sample_seq;
      o["up"]   = buf[i].uptime_sec;
      o["t"]    = roundf(buf[i].temperature * 10.0f) / 10.0f;
      o["h"]    = roundf(buf[i].humidity * 10.0f) / 10.0f;
      o["mq_r"] = roundf(buf[i].mq135_ratio * 100.0f) / 100.0f;
      o["tilt"] = buf[i].tilt_state;
      o["risk"] = buf[i].risk_level;
    }
  }
  if (buf) free(buf);

  String out;
  serializeJson(doc, out);
  return out;
}

String buildCsvExportString(int maxRecords, char separator) {
  char sep = resolveSeparator(separator);
  int cap = constrain(maxRecords, 1, 250);
  SensorData* buf = (SensorData*)malloc(sizeof(SensorData) * cap);
  int n = buf ? readRecentSamples(buf, cap) : 0;

  recordExportOperation();
  String csv = "\xEF\xBB\xBF";
  csv += "seq" + String(sep) + "session_id" + String(sep) + "unix_utc" + String(sep) +
         "uptime_sec" + String(sep) + "temp_c" + String(sep) + "humidity_pct" + String(sep) +
         "heat_index_c" + String(sep) + "dew_point_c" + String(sep) + "temp_rate_c_min" + String(sep) +
         "mq135_raw" + String(sep) + "mq135_v_pin" + String(sep) + "mq135_rs_kohm" + String(sep) +
         "mq135_ratio" + String(sep) + "mq135_est_ppm" + String(sep) + "tilt_state" + String(sep) +
         "risk_level" + String(sep) + "classifier_state" + String(sep) + "data_quality" + String(sep) +
         "cpu_temp_c" + String(sep) + "free_heap_bytes" + String(sep) + "wifi_rssi_dbm\n";
  if (buf && n > 0) {
    for (int i = 0; i < n; i++) {
      const SensorData& s = buf[i];
      csv += String(s.sample_seq) + sep +
             String(s.session_id) + sep +
             String(s.unix_timestamp) + sep +
             String(s.uptime_sec) + sep +
             String(s.temperature, 2) + sep +
             String(s.humidity, 2) + sep +
             String(s.heat_index, 2) + sep +
             String(s.dew_point, 2) + sep +
             String(s.temp_rate_minute, 3) + sep +
             String(s.mq135_raw) + sep +
             String(s.mq135_voltage, 3) + sep +
             String(s.mq135_rs_kohm, 2) + sep +
             String(s.mq135_ratio, 3) + sep +
             String(s.mq135_ppm_est, 1) + sep +
             String(s.tilt_state) + sep +
             String(s.risk_level) + sep +
             String(s.classifier_state) + sep +
             String(s.data_quality) + sep +
             String(s.cpu_temp, 1) + sep +
             String(s.free_heap) + sep +
             String(s.wifi_rssi) + "\n";
    }
  }
  if (buf) free(buf);
  return csv;
}
