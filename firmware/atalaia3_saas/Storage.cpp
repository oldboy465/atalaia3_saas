#include "Storage.h"
#include "EventManager.h"
#include <time.h>

static bool       storageReady      = false;
static SensorData ramBatch[RAM_BATCH_SIZE];
static uint8_t    ramBatchCount     = 0;

static uint32_t   flashWriteFlushes = 0;
static uint32_t   flashWriteErrors  = 0;
static uint32_t   crcRecoveries     = 0;
static bool       lastMetaCrcOk     = true;

static uint32_t computeCrc32Raw(const uint8_t* data, size_t length) {
  uint32_t crc = 0xFFFFFFFFUL;
  while (length--) {
    uint8_t b = *data++;
    crc ^= b;
    for (uint8_t k = 0; k < 8; k++) {
      crc = (crc >> 1) ^ (0xEDB88320UL & (-(int32_t)(crc & 1)));
    }
  }
  return ~crc;
}

uint16_t computeSampleCrc16(const SensorData& s) {
  const uint8_t* ptr = (const uint8_t*)&s;
  size_t len = offsetof(SensorData, crc16);
  uint16_t crc = 0xFFFFU;
  for (size_t i = 0; i < len; i++) {
    crc ^= (uint16_t)ptr[i] << 8;
    for (uint8_t bit = 0; bit < 8; bit++) {
      if (crc & 0x8000U) {
        crc = (uint16_t)((crc << 1) ^ 0x1021U);
      } else {
        crc = (uint16_t)(crc << 1);
      }
    }
  }
  return crc;
}

bool verifySampleIntegrity(const SensorData& s) {
  if (s.sample_seq == 0 || s.session_id == 0) return false;
  if (s.data_quality > DATA_INVALID) return false;
  if (s.risk_level > RISK_CRITICO) return false;
  return (computeSampleCrc16(s) == s.crc16);
}

uint32_t computeMetaCrc32(const RingMeta& m) {
  return computeCrc32Raw((const uint8_t*)&m, offsetof(RingMeta, crc32));
}

static bool createFreshBinaryRingFile() {
  if (!storageReady) return false;
  File f = LittleFS.open(FILE_BUFFER, "w");
  if (!f) {
    flashWriteErrors++;
    return false;
  }

  StorageHeader hdr;
  hdr.magic       = STORAGE_MAGIC_HEADER;
  hdr.version     = STORAGE_FORMAT_VERSION;
  hdr.record_size = sizeof(SensorData);
  hdr.capacity    = RING_BUFFER_SIZE;
  hdr.reserved    = 0;

  size_t w = f.write((const uint8_t*)&hdr, sizeof(StorageHeader));
  f.close();

  if (w != sizeof(StorageHeader)) {
    flashWriteErrors++;
    return false;
  }

  ringMeta.head_index    = 0;
  ringMeta.total_saved   = 0;
  ringMeta.valid_count   = 0;
  ringMeta.invalid_count = 0;
  saveMetadata();
  return true;
}

bool initStorageSystem() {
  Serial.println("[STORAGE] Montando particao LittleFS...");
  Serial.flush();
  if (!LittleFS.begin(true)) {
    Serial.println("[STORAGE] AVISO: LittleFS indisponivel neste esquema de particao. Rodando com lote em RAM.");
    storageReady = false;
    flashWriteErrors++;
    return false;
  }
  storageReady = true;
  Serial.printf("[STORAGE] LittleFS montado. Total: %u B | Usado: %u B\n",
                (unsigned int)LittleFS.totalBytes(), (unsigned int)LittleFS.usedBytes());
  Serial.flush();

  if (!LittleFS.exists(FILE_BUFFER)) {
    if (!createFreshBinaryRingFile()) {
      logSystemEvent(EVT_STORAGE, 2, "Buffer binario em Flash nao criado; usando lote em RAM.", "STORAGE");
      return false;
    }
    logSystemEvent(EVT_STORAGE, 0, "Arquivo binario v5 criado (4.320 posicoes = 12h @ 10s).", "STORAGE");
  } else {
    File f = LittleFS.open(FILE_BUFFER, "r");
    if (!f) {
      flashWriteErrors++;
      createFreshBinaryRingFile();
    } else {
      StorageHeader hdr;
      size_t r = f.read((uint8_t*)&hdr, sizeof(StorageHeader));
      f.close();
      if (r != sizeof(StorageHeader) ||
          hdr.magic != STORAGE_MAGIC_HEADER ||
          hdr.version != STORAGE_FORMAT_VERSION ||
          hdr.record_size != sizeof(SensorData) ||
          hdr.capacity != RING_BUFFER_SIZE) {
        crcRecoveries++;
        logSystemEvent(EVT_STORAGE, 2,
                       "Cabecalho binario incompativel/corrompido. Reinicializando buffer v5.",
                       "STORAGE");
        createFreshBinaryRingFile();
      }
    }
  }

  return true;
}

void resetSystemConfigToDefaults() {
  memset(&sysCfg, 0, sizeof(SystemConfig));
  strlcpy(sysCfg.stationId, STATION_ID_DEFAULT, sizeof(sysCfg.stationId));

  sysCfg.dhtModel            = 22;
  sysCfg.dhtLocked           = false;
  sysCfg.tiltActiveLow       = TILT_DEFAULT_ACTIVE_LOW;
  sysCfg.tiltDebounceMs      = TILT_DEFAULT_DEBOUNCE_MS;
  sysCfg.tiltStabilizeMs     = TILT_DEFAULT_STABILIZE_MS;
  sysCfg.tiltAlarmPattern    = TILT_PAT_AMBULANCE;
  sysCfg.tiltAlarmArmed      = true;

  sysCfg.mq135R0Kohm         = MQ135_RO_DEFAULT_KOHM;
  sysCfg.mq135Calibrated     = false;
  sysCfg.gasAttentionRatio   = 0.65f;
  sysCfg.gasAlertRatio       = 0.45f;
  sysCfg.gasCriticalRatio    = 0.30f;
  sysCfg.gasAlertThresholdPpm= 800.0f;
  sysCfg.gasHysteresisPpm    = GAS_HYSTERESIS_DEFAULT;
  sysCfg.warmupDurationMs    = DEFAULT_WARMUP_MS;

  sysCfg.mq2R0Kohm           = MQ2_RO_DEFAULT_KOHM;
  sysCfg.mq2Calibrated       = false;
  sysCfg.mq2AlertRatio       = 0.45f;
  sysCfg.mq2AlertThresholdPpm= 600.0f;
  sysCfg.servoDefaultAngle   = 90;
  sysCfg.servoAutoAlertSweep = false;
  sysCfg.servoTrimUs         = 0;
  sysCfg.ldrDarkRaw          = LDR_DARK_RAW_DEFAULT;
  sysCfg.ldrLightRaw         = LDR_LIGHT_RAW_DEFAULT;

  sysCfg.tempAttentionC      = 36.0f;
  sysCfg.tempAlertC          = 42.0f;
  sysCfg.tempCriticalC       = 50.0f;
  sysCfg.tempHysteresisC     = 1.5f;
  sysCfg.thermalRateTrigger  = THERMAL_RATE_TRIGGER_C_MIN;

  sysCfg.masterSoundEnabled   = true;
  sysCfg.alarmsAudioEnabled   = true;
  sysCfg.tiltSoundEnabled     = true;
  sysCfg.nightMuteEnabled     = false;
  sysCfg.collectionBeepEnabled= true;
  sysCfg.beepPulseMs          = 110;

  sysCfg.ledGreenMode        = LED_G_AUTO;
  sysCfg.ledBlueMode         = LED_B_AUTO;
  sysCfg.ledRedMode          = LED_R_AUTO;
  sysCfg.ledGreenPwm         = 180;
  sysCfg.ledBluePwm          = 220;
  sysCfg.ledRedPwm           = 255;
  sysCfg.ledGreenBlinkMs     = 500;

  sysCfg.privacyMode         = PRIVACY_TECHNICAL;
  sysCfg.privacyShowIp       = false;
  sysCfg.privacyShowLocation = true;
  sysCfg.privacyShowWifi     = true;
  sysCfg.tgChartIntervalMin  = 60;
  sysCfg.tgReportIntervalMin = 60;

  sysCfg.notifyGas           = true;
  sysCfg.notifyThermal       = true;
  sysCfg.notifyAbruptChange  = true;
  sysCfg.notifySensorFail    = true;
  sysCfg.notifyMotion        = true;
  sysCfg.notifyDisconnect    = true;
  sysCfg.notifyReconnect     = true;
  sysCfg.notifyLowHeap       = true;
  sysCfg.notifyStorage       = true;
  sysCfg.notifyTelegramFail  = true;
  sysCfg.alertCooldownSec    = 30;

  strlcpy(sysCfg.remoteEndpoint, "", sizeof(sysCfg.remoteEndpoint));
  sysCfg.remoteTelemetryEnabled = false;
  sysCfg.csvSeparator        = ';';
}

void loadSystemConfig() {
  resetSystemConfigToDefaults();
  if (!storageReady || !LittleFS.exists(FILE_CONFIG)) return;

  File f = LittleFS.open(FILE_CONFIG, "r");
  if (!f) return;

  JsonDocument doc;
  if (deserializeJson(doc, f) == DeserializationError::Ok) {
    strlcpy(sysCfg.stationId, doc["station_id"] | STATION_ID_DEFAULT, sizeof(sysCfg.stationId));
    sysCfg.dhtModel            = doc["dht_model"] | 22;
    sysCfg.dhtLocked           = doc["dht_locked"] | false;
    sysCfg.tiltActiveLow       = doc["tilt_active_low"] | TILT_DEFAULT_ACTIVE_LOW;
    sysCfg.tiltDebounceMs      = doc["tilt_debounce_ms"] | TILT_DEFAULT_DEBOUNCE_MS;
    sysCfg.tiltStabilizeMs     = doc["tilt_stabilize_ms"] | TILT_DEFAULT_STABILIZE_MS;
    sysCfg.tiltAlarmPattern    = doc["tilt_pattern"] | TILT_PAT_AMBULANCE;
    sysCfg.tiltAlarmArmed      = doc["tilt_armed"] | true;

    sysCfg.mq135R0Kohm         = doc["mq_r0"] | MQ135_RO_DEFAULT_KOHM;
    sysCfg.mq135Calibrated     = doc["mq_cal"] | false;
    sysCfg.gasAttentionRatio   = doc["gas_att_r"] | 0.65f;
    sysCfg.gasAlertRatio       = doc["gas_alt_r"] | 0.45f;
    sysCfg.gasCriticalRatio    = doc["gas_crit_r"] | 0.30f;
    sysCfg.gasAlertThresholdPpm= doc["gas_ppm_th"] | 800.0f;
    sysCfg.gasHysteresisPpm    = doc["gas_hyst"] | GAS_HYSTERESIS_DEFAULT;
    sysCfg.warmupDurationMs    = doc["warmup_ms"] | DEFAULT_WARMUP_MS;
    sysCfg.mq2R0Kohm           = doc["mq2_r0"] | MQ2_RO_DEFAULT_KOHM;
    sysCfg.mq2Calibrated       = doc["mq2_cal"] | false;
    sysCfg.mq2AlertRatio       = doc["mq2_alt_r"] | 0.45f;
    sysCfg.mq2AlertThresholdPpm= doc["mq2_ppm_th"] | 600.0f;
    sysCfg.servoDefaultAngle   = doc["srv_ang"] | 90;
    sysCfg.servoAutoAlertSweep = doc["srv_auto"] | false;
    sysCfg.servoTrimUs         = doc["srv_trim"] | 0;
    sysCfg.ldrDarkRaw          = doc["ldr_dark"] | LDR_DARK_RAW_DEFAULT;
    sysCfg.ldrLightRaw         = doc["ldr_light"] | LDR_LIGHT_RAW_DEFAULT;

    sysCfg.tempAttentionC      = doc["t_att"] | 36.0f;
    sysCfg.tempAlertC          = doc["t_alt"] | 42.0f;
    sysCfg.tempCriticalC       = doc["t_crit"] | 50.0f;
    sysCfg.tempHysteresisC     = doc["t_hyst"] | 1.5f;
    sysCfg.thermalRateTrigger  = doc["dt_trig"] | THERMAL_RATE_TRIGGER_C_MIN;

    sysCfg.masterSoundEnabled   = doc["snd_master"] | true;
    sysCfg.alarmsAudioEnabled   = doc["snd_alarms"] | true;
    sysCfg.tiltSoundEnabled     = doc["snd_tilt"] | true;
    sysCfg.nightMuteEnabled     = doc["snd_night"] | false;
    sysCfg.collectionBeepEnabled= doc["snd_col"] | true;
    sysCfg.beepPulseMs          = doc["snd_pulse"] | 110;

    sysCfg.ledGreenMode        = doc["led_g_mode"] | LED_G_AUTO;
    sysCfg.ledBlueMode         = doc["led_b_mode"] | LED_B_AUTO;
    sysCfg.ledRedMode          = doc["led_r_mode"] | LED_R_AUTO;
    sysCfg.ledGreenPwm         = doc["led_g_pwm"] | 180;
    sysCfg.ledBluePwm          = doc["led_b_pwm"] | 220;
    sysCfg.ledRedPwm           = doc["led_r_pwm"] | 255;
    sysCfg.ledGreenBlinkMs     = doc["led_g_blink"] | 500;

    sysCfg.privacyMode         = doc["priv_mode"] | PRIVACY_TECHNICAL;
    sysCfg.privacyShowIp       = doc["priv_ip"] | false;
    sysCfg.privacyShowLocation = doc["priv_loc"] | true;
    sysCfg.privacyShowWifi     = doc["priv_wifi"] | true;
    sysCfg.tgChartIntervalMin  = doc["tg_chart_m"] | 60;
    sysCfg.tgReportIntervalMin = doc["tg_rep_m"] | 60;

    sysCfg.notifyGas           = doc["n_gas"] | true;
    sysCfg.notifyThermal       = doc["n_th"] | true;
    sysCfg.notifyAbruptChange  = doc["n_abrupt"] | true;
    sysCfg.notifySensorFail    = doc["n_sens"] | true;
    sysCfg.notifyMotion        = doc["n_mot"] | true;
    sysCfg.notifyDisconnect    = doc["n_disc"] | true;
    sysCfg.notifyReconnect     = doc["n_rec"] | true;
    sysCfg.notifyLowHeap       = doc["n_heap"] | true;
    sysCfg.notifyStorage       = doc["n_stor"] | true;
    sysCfg.notifyTelegramFail  = doc["n_tgf"] | true;
    sysCfg.alertCooldownSec    = doc["n_cool"] | 30;

    strlcpy(sysCfg.remoteEndpoint, doc["rem_ep"] | "", sizeof(sysCfg.remoteEndpoint));
    sysCfg.remoteTelemetryEnabled = doc["rem_en"] | false;
    const char* sepStr = doc["csv_sep"] | ";";
    sysCfg.csvSeparator = (sepStr[0] != '\0') ? sepStr[0] : ';';
  }
  f.close();
}

bool saveSystemConfig() {
  if (!storageReady) return false;
  File f = LittleFS.open(FILE_CONFIG, "w");
  if (!f) {
    flashWriteErrors++;
    return false;
  }

  JsonDocument doc;
  doc["station_id"]   = sysCfg.stationId;
  doc["dht_model"]    = sysCfg.dhtModel;
  doc["dht_locked"]   = sysCfg.dhtLocked;
  doc["tilt_active_low"] = sysCfg.tiltActiveLow;
  doc["tilt_debounce_ms"] = sysCfg.tiltDebounceMs;
  doc["tilt_stabilize_ms"] = sysCfg.tiltStabilizeMs;
  doc["tilt_pattern"] = sysCfg.tiltAlarmPattern;
  doc["tilt_armed"]   = sysCfg.tiltAlarmArmed;

  doc["mq_r0"]        = sysCfg.mq135R0Kohm;
  doc["mq_cal"]       = sysCfg.mq135Calibrated;
  doc["gas_att_r"]    = sysCfg.gasAttentionRatio;
  doc["gas_alt_r"]    = sysCfg.gasAlertRatio;
  doc["gas_crit_r"]   = sysCfg.gasCriticalRatio;
  doc["gas_ppm_th"]   = sysCfg.gasAlertThresholdPpm;
  doc["gas_hyst"]     = sysCfg.gasHysteresisPpm;
  doc["warmup_ms"]    = sysCfg.warmupDurationMs;
  doc["mq2_r0"]       = sysCfg.mq2R0Kohm;
  doc["mq2_cal"]      = sysCfg.mq2Calibrated;
  doc["mq2_alt_r"]    = sysCfg.mq2AlertRatio;
  doc["mq2_ppm_th"]   = sysCfg.mq2AlertThresholdPpm;
  doc["srv_ang"]      = sysCfg.servoDefaultAngle;
  doc["srv_auto"]     = sysCfg.servoAutoAlertSweep;
  doc["srv_trim"]     = sysCfg.servoTrimUs;
  doc["ldr_dark"]     = sysCfg.ldrDarkRaw;
  doc["ldr_light"]    = sysCfg.ldrLightRaw;

  doc["t_att"]        = sysCfg.tempAttentionC;
  doc["t_alt"]        = sysCfg.tempAlertC;
  doc["t_crit"]       = sysCfg.tempCriticalC;
  doc["t_hyst"]       = sysCfg.tempHysteresisC;
  doc["dt_trig"]      = sysCfg.thermalRateTrigger;

  doc["snd_master"]   = sysCfg.masterSoundEnabled;
  doc["snd_alarms"]   = sysCfg.alarmsAudioEnabled;
  doc["snd_tilt"]     = sysCfg.tiltSoundEnabled;
  doc["snd_night"]    = sysCfg.nightMuteEnabled;
  doc["snd_col"]      = sysCfg.collectionBeepEnabled;
  doc["snd_pulse"]    = sysCfg.beepPulseMs;

  doc["led_g_mode"]   = sysCfg.ledGreenMode;
  doc["led_b_mode"]   = sysCfg.ledBlueMode;
  doc["led_r_mode"]   = sysCfg.ledRedMode;
  doc["led_g_pwm"]    = sysCfg.ledGreenPwm;
  doc["led_b_pwm"]    = sysCfg.ledBluePwm;
  doc["led_r_pwm"]    = sysCfg.ledRedPwm;
  doc["led_g_blink"]  = sysCfg.ledGreenBlinkMs;

  doc["priv_mode"]    = sysCfg.privacyMode;
  doc["priv_ip"]      = sysCfg.privacyShowIp;
  doc["priv_loc"]     = sysCfg.privacyShowLocation;
  doc["priv_wifi"]    = sysCfg.privacyShowWifi;
  doc["tg_chart_m"]   = sysCfg.tgChartIntervalMin;
  doc["tg_rep_m"]     = sysCfg.tgReportIntervalMin;

  doc["n_gas"]        = sysCfg.notifyGas;
  doc["n_th"]         = sysCfg.notifyThermal;
  doc["n_abrupt"]     = sysCfg.notifyAbruptChange;
  doc["n_sens"]       = sysCfg.notifySensorFail;
  doc["n_mot"]        = sysCfg.notifyMotion;
  doc["n_disc"]       = sysCfg.notifyDisconnect;
  doc["n_rec"]        = sysCfg.notifyReconnect;
  doc["n_heap"]       = sysCfg.notifyLowHeap;
  doc["n_stor"]       = sysCfg.notifyStorage;
  doc["n_tgf"]        = sysCfg.notifyTelegramFail;
  doc["n_cool"]       = sysCfg.alertCooldownSec;

  doc["rem_ep"]       = sysCfg.remoteEndpoint;
  doc["rem_en"]       = sysCfg.remoteTelemetryEnabled;
  char sepBuf[2] = { sysCfg.csvSeparator, '\0' };
  doc["csv_sep"]      = sepBuf;

  size_t w = serializeJson(doc, f);
  f.close();
  if (w == 0) {
    flashWriteErrors++;
    return false;
  }
  return true;
}

void loadMetadata() {
  memset(&ringMeta, 0, sizeof(RingMeta));
  ringMeta.next_sample_seq = 1;
  lastMetaCrcOk = true;

  if (!storageReady || !LittleFS.exists(FILE_META)) return;

  File f = LittleFS.open(FILE_META, "r");
  if (!f) return;

  RingMeta tmp;
  size_t r = f.read((uint8_t*)&tmp, sizeof(RingMeta));
  f.close();

  if (r == sizeof(RingMeta)) {
    uint32_t expected = computeMetaCrc32(tmp);
    if (expected == tmp.crc32 &&
        tmp.head_index < RING_BUFFER_SIZE &&
        tmp.total_saved <= RING_BUFFER_SIZE) {
      ringMeta = tmp;
      if (ringMeta.next_sample_seq == 0) ringMeta.next_sample_seq = 1;
      lastMetaCrcOk = true;
      logSystemEvent(EVT_STORAGE, 0,
                     "Metadados recuperados: " + String(ringMeta.total_saved) + "/" +
                     String(RING_BUFFER_SIZE) + " amostras.",
                     "STORAGE");
    } else {
      lastMetaCrcOk = false;
      crcRecoveries++;
      ringMeta.head_index  = 0;
      ringMeta.total_saved = 0;
      logSystemEvent(EVT_STORAGE, 2,
                     "CRC de metadados invalido; recuperacao segura aplicada.",
                     "STORAGE");
    }
  }
}

bool saveMetadata() {
  if (!storageReady) return false;
  ringMeta.crc32 = computeMetaCrc32(ringMeta);

  File f = LittleFS.open(FILE_META, "w");
  if (!f) {
    flashWriteErrors++;
    return false;
  }

  size_t w = f.write((const uint8_t*)&ringMeta, sizeof(RingMeta));
  f.close();
  if (w != sizeof(RingMeta)) {
    flashWriteErrors++;
    return false;
  }
  lastMetaCrcOk = true;
  return true;
}

void incrementBootCounter() {
  ringMeta.boot_count++;
  saveMetadata();
}

// FIFO REAL: quando LittleFS encher ou atingir o limite, remove a metade mais antiga
static bool pruneOldestHalfFromStorage() {
  if (!storageReady) return false;
  uint32_t total = ringMeta.total_saved;
  if (total < 4) {
    return createFreshBinaryRingFile();
  }

  uint32_t keepCount = total / 2U;
  Serial.printf("[STORAGE][FIFO] Memoria cheia (%u/%u). Apagando metade mais antiga, mantendo %u recentes...\n",
                (unsigned int)total, (unsigned int)RING_BUFFER_SIZE, (unsigned int)keepCount);

  SensorData* keepBuf = (SensorData*)malloc(sizeof(SensorData) * keepCount);
  if (!keepBuf) {
    // Fallback seguro se RAM estiver justa: reinicia buffer binario
    Serial.println("[STORAGE][FIFO] RAM insuficiente para compactacao; reiniciando buffer binario.");
    return createFreshBinaryRingFile();
  }

  int readN = readRecentSamples(keepBuf, (int)keepCount);
  if (!createFreshBinaryRingFile()) {
    free(keepBuf);
    return false;
  }

  File f = LittleFS.open(FILE_BUFFER, "r+");
  if (!f) {
    free(keepBuf);
    return false;
  }

  uint32_t written = 0;
  for (int i = 0; i < readN; i++) {
    size_t offset = sizeof(StorageHeader) + ((size_t)i * sizeof(SensorData));
    if (!f.seek(offset) || f.write((const uint8_t*)&keepBuf[i], sizeof(SensorData)) != sizeof(SensorData)) {
      flashWriteErrors++;
      break;
    }
    if (keepBuf[i].data_quality == DATA_VALID) ringMeta.valid_count++;
    else ringMeta.invalid_count++;
    written++;
  }
  f.close();
  free(keepBuf);

  ringMeta.head_index = written % RING_BUFFER_SIZE;
  ringMeta.total_saved = written;
  saveMetadata();
  Serial.printf("[STORAGE][FIFO] Compactacao concluida: %u amostras preservadas.\n", (unsigned int)written);
  return true;
}

void flushRamBatchToFlash() {
  if (storageReady) {
    size_t totalB = LittleFS.totalBytes();
    size_t usedB = LittleFS.usedBytes();
    size_t freeB = (totalB >= usedB) ? (totalB - usedB) : 0;
    if (freeB < 24576U || ringMeta.total_saved >= RING_BUFFER_SIZE) {
      pruneOldestHalfFromStorage();
    }
  }
  if (!storageReady || ramBatchCount == 0) return;

  File f = LittleFS.open(FILE_BUFFER, "r+");
  if (!f) {
    if (!createFreshBinaryRingFile()) return;
    f = LittleFS.open(FILE_BUFFER, "r+");
    if (!f) return;
  }

  uint8_t writtenInBatch = 0;
  for (uint8_t i = 0; i < ramBatchCount; i++) {
    uint32_t slot = ringMeta.head_index % RING_BUFFER_SIZE;
    size_t offset = sizeof(StorageHeader) + ((size_t)slot * sizeof(SensorData));

    if (!f.seek(offset)) {
      flashWriteErrors++;
      break;
    }

    size_t w = f.write((const uint8_t*)&ramBatch[i], sizeof(SensorData));
    if (w != sizeof(SensorData)) {
      flashWriteErrors++;
      f.close();
      pruneOldestHalfFromStorage();
      return;
    }

    ringMeta.head_index = (slot + 1U) % RING_BUFFER_SIZE;
    if (ringMeta.total_saved < RING_BUFFER_SIZE) {
      ringMeta.total_saved++;
    }

    if (ramBatch[i].data_quality == DATA_VALID) {
      ringMeta.valid_count++;
    } else {
      ringMeta.invalid_count++;
    }
    writtenInBatch++;
  }

  f.close();
  flashWriteFlushes++;

  if (writtenInBatch > 0) {
    saveMetadata();
  }

  if (writtenInBatch < ramBatchCount) {
    uint8_t rem = ramBatchCount - writtenInBatch;
    for (uint8_t j = 0; j < rem; j++) {
      ramBatch[j] = ramBatch[writtenInBatch + j];
    }
    ramBatchCount = rem;
  } else {
    ramBatchCount = 0;
  }
}

void appendSampleToStorage(const SensorData& sample) {
  SensorData s = sample;
  s.sample_seq = ringMeta.next_sample_seq++;
  s.session_id = currentSessionId;
  s.crc16      = computeSampleCrc16(s);

  if (ramBatchCount < RAM_BATCH_SIZE) {
    ramBatch[ramBatchCount++] = s;
  } else {
    flushRamBatchToFlash();
    if (ramBatchCount < RAM_BATCH_SIZE) {
      ramBatch[ramBatchCount++] = s;
    } else {
      for (uint8_t i = 0; i < RAM_BATCH_SIZE - 1; i++) ramBatch[i] = ramBatch[i + 1];
      ramBatch[RAM_BATCH_SIZE - 1] = s;
    }
  }

  if (ramBatchCount >= RAM_BATCH_SIZE && storageReady) {
    flushRamBatchToFlash();
  }
}

int readRecentSamples(SensorData* outArray, int maxSamples) {
  if (!outArray || maxSamples <= 0) return 0;

  int collected = 0;

  for (int i = (int)ramBatchCount - 1; i >= 0 && collected < maxSamples; i--) {
    if (verifySampleIntegrity(ramBatch[i])) {
      outArray[collected++] = ramBatch[i];
    }
  }

  if (storageReady && ringMeta.total_saved > 0 && collected < maxSamples) {
    File f = LittleFS.open(FILE_BUFFER, "r");
    if (f) {
      uint32_t available = ringMeta.total_saved;
      uint32_t idx = (ringMeta.head_index == 0) ? (RING_BUFFER_SIZE - 1U) : (ringMeta.head_index - 1U);

      for (uint32_t k = 0; k < available && collected < maxSamples; k++) {
        size_t offset = sizeof(StorageHeader) + ((size_t)idx * sizeof(SensorData));
        SensorData rec;
        if (f.seek(offset) && f.read((uint8_t*)&rec, sizeof(SensorData)) == sizeof(SensorData)) {
          if (verifySampleIntegrity(rec)) {
            outArray[collected++] = rec;
          } else {
            crcRecoveries++;
          }
        }
        idx = (idx == 0) ? (RING_BUFFER_SIZE - 1U) : (idx - 1U);
      }
      f.close();
    }
  }

  for (int i = 0; i < collected / 2; i++) {
    SensorData tmp = outArray[i];
    outArray[i] = outArray[collected - 1 - i];
    outArray[collected - 1 - i] = tmp;
  }

  return collected;
}

int readSamplesInWindow(SensorData* outArray, int maxSamples, uint32_t windowSeconds) {
  if (!outArray || maxSamples <= 0) return 0;
  int rawCount = readRecentSamples(outArray, maxSamples);
  if (rawCount <= 0 || windowSeconds == 0) return rawCount;

  const SensorData& newest = outArray[rawCount - 1];
  int kept = 0;

  for (int i = 0; i < rawCount; i++) {
    bool inWin = false;
    if (newest.unix_timestamp > 1700000000UL && outArray[i].unix_timestamp > 1700000000UL) {
      if (newest.unix_timestamp >= outArray[i].unix_timestamp &&
          (newest.unix_timestamp - outArray[i].unix_timestamp) <= windowSeconds) {
        inWin = true;
      }
    } else if (outArray[i].session_id == newest.session_id) {
      if (newest.uptime_sec >= outArray[i].uptime_sec &&
          (newest.uptime_sec - outArray[i].uptime_sec) <= windowSeconds) {
        inWin = true;
      }
    }

    if (inWin) {
      outArray[kept++] = outArray[i];
    }
  }

  return kept;
}

bool clearRingBufferStorage(bool recordClearEvent) {
  ramBatchCount = 0;
  bool ok = storageReady ? createFreshBinaryRingFile() : true;
  ringMeta.valid_count   = 0;
  ringMeta.invalid_count = 0;
  if (recordClearEvent) {
    ringMeta.clear_count++;
  }
  saveMetadata();

  if (recordClearEvent) {
    logSystemEvent(EVT_STORAGE, 1,
                   "Banco de amostras limpo manualmente (contador #" + String(ringMeta.clear_count) + ").",
                   "STORAGE");
  }
  return ok;
}

void recordExportOperation() {
  ringMeta.export_count++;
  time_t nowEpoch = 0;
  if (ntpSynced) {
    time(&nowEpoch);
  }
  ringMeta.last_export_ts = (nowEpoch > 1700000000) ? (uint32_t)nowEpoch : (millis() / 1000UL);
  saveMetadata();
  logSystemEvent(EVT_EXPORT, 0,
                 "Exportacao de dados registrada (#" + String(ringMeta.export_count) + ").",
                 "STORAGE");
}

int loadSavedWifiNetworks(SavedWifiEntry* outList, int maxEntries) {
  if (!outList || maxEntries <= 0 || !storageReady || !LittleFS.exists(FILE_WIFI_LIST)) return 0;

  File f = LittleFS.open(FILE_WIFI_LIST, "r");
  if (!f) return 0;

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, f);
  f.close();
  if (err) return 0;

  JsonArray arr = doc["networks"].as<JsonArray>();
  int count = 0;
  for (JsonObject item : arr) {
    if (count >= maxEntries) break;
    const char* s = item["ssid"] | "";
    if (strlen(s) == 0) continue;
    strlcpy(outList[count].ssid, s, sizeof(outList[count].ssid));
    strlcpy(outList[count].pass, item["pass"] | "", sizeof(outList[count].pass));
    outList[count].isOpen   = item["open"] | false;
    outList[count].lastRssi = item["rssi"] | -70;
    outList[count].channel  = item["ch"] | 1;
    count++;
  }
  return count;
}

static bool writeSavedWifiList(const SavedWifiEntry* list, int count) {
  if (!storageReady) return false;
  File f = LittleFS.open(FILE_WIFI_LIST, "w");
  if (!f) {
    flashWriteErrors++;
    return false;
  }

  JsonDocument doc;
  JsonArray arr = doc["networks"].to<JsonArray>();
  for (int i = 0; i < count; i++) {
    JsonObject obj = arr.add<JsonObject>();
    obj["ssid"] = list[i].ssid;
    obj["pass"] = list[i].pass;
    obj["open"] = list[i].isOpen;
    obj["rssi"] = list[i].lastRssi;
    obj["ch"]   = list[i].channel;
  }

  size_t w = serializeJson(doc, f);
  f.close();
  return (w > 0);
}

bool addOrUpdateSavedWifiNetwork(const String& ssid, const String& pass, bool isOpen, int8_t rssi, uint8_t ch) {
  if (ssid.length() == 0 || ssid.length() >= 33) return false;

  SavedWifiEntry list[MAX_SAVED_WIFI_NETWORKS];
  int count = loadSavedWifiNetworks(list, MAX_SAVED_WIFI_NETWORKS);

  int foundIdx = -1;
  for (int i = 0; i < count; i++) {
    if (ssid == String(list[i].ssid)) {
      foundIdx = i;
      break;
    }
  }

  if (foundIdx >= 0) {
    strlcpy(list[foundIdx].pass, pass.c_str(), sizeof(list[foundIdx].pass));
    list[foundIdx].isOpen   = isOpen;
    list[foundIdx].lastRssi = rssi;
    list[foundIdx].channel  = ch;
  } else {
    if (count < MAX_SAVED_WIFI_NETWORKS) {
      foundIdx = count++;
    } else {
      for (int i = 0; i < MAX_SAVED_WIFI_NETWORKS - 1; i++) {
        list[i] = list[i + 1];
      }
      foundIdx = MAX_SAVED_WIFI_NETWORKS - 1;
    }
    strlcpy(list[foundIdx].ssid, ssid.c_str(), sizeof(list[foundIdx].ssid));
    strlcpy(list[foundIdx].pass, pass.c_str(), sizeof(list[foundIdx].pass));
    list[foundIdx].isOpen   = isOpen;
    list[foundIdx].lastRssi = rssi;
    list[foundIdx].channel  = ch;
  }

  return writeSavedWifiList(list, count);
}

bool removeSavedWifiNetwork(const String& ssid) {
  SavedWifiEntry list[MAX_SAVED_WIFI_NETWORKS];
  int count = loadSavedWifiNetworks(list, MAX_SAVED_WIFI_NETWORKS);

  int newCount = 0;
  bool removed = false;
  for (int i = 0; i < count; i++) {
    if (ssid == String(list[i].ssid)) {
      removed = true;
      continue;
    }
    list[newCount++] = list[i];
  }

  if (removed) {
    writeSavedWifiList(list, newCount);
  }
  return removed;
}

bool clearAllSavedWifiNetworks() {
  if (storageReady && LittleFS.exists(FILE_WIFI_LIST)) {
    return LittleFS.remove(FILE_WIFI_LIST);
  }
  return true;
}

StorageDiagnostics getStorageDiagnostics() {
  StorageDiagnostics d;
  memset(&d, 0, sizeof(d));
  d.mounted         = storageReady;
  d.totalBytes      = storageReady ? LittleFS.totalBytes() : 0;
  d.usedBytes       = storageReady ? LittleFS.usedBytes() : 0;
  d.freeBytes       = (d.totalBytes >= d.usedBytes) ? (d.totalBytes - d.usedBytes) : 0;
  d.capacityRecords = RING_BUFFER_SIZE;
  d.storedRecords   = ringMeta.total_saved + ramBatchCount;
  if (d.storedRecords > RING_BUFFER_SIZE) d.storedRecords = RING_BUFFER_SIZE;
  d.headIndex       = ringMeta.head_index;
  d.nextSeq         = ringMeta.next_sample_seq;
  d.validCount      = ringMeta.valid_count;
  d.invalidCount    = ringMeta.invalid_count;
  d.exportCount     = ringMeta.export_count;
  d.clearCount      = ringMeta.clear_count;
  d.bootCount       = ringMeta.boot_count;
  d.lastExportTs    = ringMeta.last_export_ts;
  d.flashWriteFlushes = flashWriteFlushes;
  d.flashWriteErrors  = flashWriteErrors;
  d.crcRecoveries     = crcRecoveries;
  d.metaCrcValid      = lastMetaCrcOk;
  return d;
}
