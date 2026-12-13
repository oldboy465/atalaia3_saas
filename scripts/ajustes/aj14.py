import os

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW_DIR = os.path.join(ROOT, "firmware", "atalaia3_saas")
SENSORS_CPP_PATH = os.path.join(FW_DIR, "Sensors.cpp")

SENSORS_CPP_FULL = r'''#include "Sensors.h"
#include "Actuators.h"
#include "Storage.h"
#include "Diagnostics.h"
#include "EventManager.h"
#include "AtalaiaModel.h"
#include <math.h>
#include <time.h>

static DHT dht11Driver(PIN_DHT, DHT11);
static DHT dht22Driver(PIN_DHT, DHT22);
static uint8_t activeDhtModel = DHT_SENSOR_TYPE;

static float lastValidTemp = 25.0f;
static float lastValidHum  = 60.0f;
static bool  hasValidDht   = false;
static unsigned long lastDhtReadMs = 0;
static uint8_t consecutiveDhtFails = 0;
static uint8_t dhtHealthState = SENSOR_WARMING;

// Estado binário do SW-520D (D23): leitura inicial, debounce e janela de alarme
static bool          lastStableTiltLogic   = false;
static bool          candidateTiltLogic    = false;
static unsigned long candidateSinceMs    = 0;
static bool          tiltWindowActive      = false;
static unsigned long tiltWindowEndMs       = 0;
static unsigned long tiltActiveStartMs   = 0;
static unsigned long tiltLastChangeMs    = 0;
static unsigned long tiltCooldownUntilMs = 0;
static uint32_t      tiltEventCount      = 0;
static uint32_t      tiltRepeatedCount   = 0;
static uint32_t      tiltAccumSec        = 0;
static uint32_t      tiltLastDurSec      = 0;

struct TempSamplePoint {
  float    temp;
  uint32_t uptimeSec;
};
static TempSamplePoint tempHistory[THERMAL_WINDOW_SAMPLES];
static int tempHistoryCount = 0;

static float   mqBaselineRatio        = 1.0f;
static bool    mqBaselineInitialized  = false;
static float   mq2BaselineRatio       = 1.0f;
static bool    mq2BaselineInitialized = false;
static uint8_t thermalPersistCnt      = 0;
static uint8_t gasPersistCnt          = 0;
static bool    gasAlarmLatched        = false;
static bool    thermAlarmLatched      = false;

static void recoverDhtBus1Wire() {
  pinMode(PIN_DHT, OUTPUT);
  digitalWrite(PIN_DHT, HIGH);
  delayMicroseconds(200);
  pinMode(PIN_DHT, INPUT_PULLUP);
}

static bool tryReadDhtModel(uint8_t model, float& outT, float& outH) {
  DHT* drv = (model == DHT22) ? &dht22Driver : &dht11Driver;
  float h = drv->readHumidity(true);
  float t = drv->readTemperature(false, false);

  if (isnan(t) || isnan(h)) return false;

  if (model == DHT11) {
    if (t < 0.0f || t > 55.0f || h < 15.0f || h > 95.0f) return false;
  } else {
    if (t < -40.0f || t > 85.0f || h < 0.0f || h > 100.0f) return false;
  }

  outT = t;
  outH = h;
  return true;
}

const char* getDhtTypeLabel() {
  return (activeDhtModel == DHT22) ? "DHT22" : "DHT11";
}

uint8_t getActiveDhtModel() {
  return activeDhtModel;
}

bool setDhtModelConfig(uint8_t model, bool lockModel) {
  if (model != 11 && model != 22 && model != DHT11 && model != DHT22) return false;
  uint8_t norm = (model == 22 || model == DHT22) ? DHT22 : DHT11;
  activeDhtModel      = norm;
  sysCfg.dhtModel     = (norm == DHT22) ? 22 : 11;
  sysCfg.dhtLocked    = lockModel;
  consecutiveDhtFails = 0;
  recoverDhtBus1Wire();
  if (norm == DHT22) dht22Driver.begin();
  else dht11Driver.begin();
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0,
                 String("DHT (D4) configurado para ") + getDhtTypeLabel() + (lockModel ? " [FIXO]" : " [AUTO]"),
                 "DHT");
  return true;
}

void initSensors() {
  pinMode(PIN_DHT, INPUT_PULLUP);
  pinMode(PIN_TILT_SW, INPUT_PULLUP);

  analogReadResolution(12);
  analogSetPinAttenuation(PIN_MQ135_AO, ADC_11db);
  pinMode(PIN_MQ135_AO, INPUT);
  analogSetPinAttenuation(PIN_MQ2_AO, ADC_11db);
  pinMode(PIN_MQ2_AO, INPUT);
  analogSetPinAttenuation(PIN_LDR_AO, ADC_11db);
  pinMode(PIN_LDR_AO, INPUT);

  activeDhtModel = (sysCfg.dhtModel == 11 || sysCfg.dhtModel == DHT11) ? DHT11 : DHT22;
  dht11Driver.begin();
  dht22Driver.begin();

  int rawPin = digitalRead(PIN_TILT_SW);
  lastStableTiltLogic = (rawPin == LOW);
  candidateTiltLogic  = lastStableTiltLogic;
  candidateSinceMs    = millis();
  tiltWindowActive    = false;
  tiltWindowEndMs     = 0;

  memset(&currentData, 0, sizeof(SensorData));
  currentData.session_id       = currentSessionId;
  currentData.temperature      = lastValidTemp;
  currentData.humidity         = lastValidHum;
  currentData.heat_index       = calculateHeatIndex(lastValidTemp, lastValidHum);
  currentData.dew_point        = calculateDewPoint(lastValidTemp, lastValidHum);
  currentData.tilt_state       = 0;
  currentData.dht_state        = SENSOR_WARMING;
  currentData.mq_state         = SENSOR_WARMING;
  currentData.data_quality     = DATA_SUSPECT;
  currentData.risk_level       = RISK_NORMAL;
  currentData.classifier_state = CLS_AMBIENTE_ESTAVEL;

  logSystemEvent(EVT_SENSOR, 0,
                 String("Sensores inicializados: DHT=") + getDhtTypeLabel() +
                 " (D4), MQ135=D34, MQ2=D32, LDR=D35, SW520D=D23, SG90=D13, BUZZER=D14.",
                 "SENSORS");
}

static bool readDhtNonBlockingSafe(float& outT, float& outH) {
  unsigned long now = millis();
  if (now - lastDhtReadMs < DHT_MIN_READ_INTERVAL_MS && hasValidDht) {
    outT = lastValidTemp;
    outH = lastValidHum;
    return true;
  }
  lastDhtReadMs = now;

  float t = NAN, h = NAN;
  bool ok = false;

  uint8_t primary   = activeDhtModel;
  uint8_t secondary = (primary == DHT22) ? DHT11 : DHT22;

  for (uint8_t i = 0; i < DHT_MAX_RETRIES; i++) {
    if (tryReadDhtModel(primary, t, h)) {
      ok = true;
      break;
    }
    if (i == 1) recoverDhtBus1Wire();
  }

  if (!ok && !sysCfg.dhtLocked) {
    recoverDhtBus1Wire();
    if (secondary == DHT22) dht22Driver.begin();
    else dht11Driver.begin();
    for (uint8_t i = 0; i < 2; i++) {
      if (tryReadDhtModel(secondary, t, h)) {
        activeDhtModel  = secondary;
        sysCfg.dhtModel = (secondary == DHT22) ? 22 : 11;
        ok = true;
        logSystemEvent(EVT_SENSOR, 1,
                       String("Auto-deteccao DHT D4 alterou modelo para ") + getDhtTypeLabel(),
                       "DHT");
        break;
      }
    }
  }

  if (ok) {
    if (hasValidDht && consecutiveDhtFails < 2) {
      if (fabs(t - lastValidTemp) > 15.0f || fabs(h - lastValidHum) > 40.0f) {
        consecutiveDhtFails++;
        diagDhtErrors++;
        dhtHealthState = SENSOR_DEGRADED;
        outT = lastValidTemp;
        outH = lastValidHum;
        return false;
      }
    }

    lastValidTemp = t;
    lastValidHum  = h;
    hasValidDht   = true;
    consecutiveDhtFails = 0;
    dhtHealthState = SENSOR_OK;
    stopSensorFailAlarm();
    outT = t;
    outH = h;
    return true;
  }

  consecutiveDhtFails++;
  diagDhtErrors++;
  if (consecutiveDhtFails >= 4) {
    dhtHealthState = SENSOR_FAIL;
    startSensorFailAlarm();
    logSystemEvent(EVT_SENSOR, 2, "Falha persistente na leitura do sensor DHT22 (D4).", "DHT");
  } else {
    dhtHealthState = SENSOR_DEGRADED;
  }

  outT = lastValidTemp;
  outH = lastValidHum;
  return false;
}

Mq135Reading readMq135Detailed(float tempC, float humPct) {
  Mq135Reading r;
  memset(&r, 0, sizeof(Mq135Reading));

  const int N = 12;
  int vals[N];
  for (int i = 0; i < N; i++) {
    vals[i] = analogRead(PIN_MQ135_AO);
  }
  for (int i = 0; i < N - 1; i++) {
    for (int j = i + 1; j < N; j++) {
      if (vals[j] < vals[i]) {
        int tmp = vals[i];
        vals[i] = vals[j];
        vals[j] = tmp;
      }
    }
  }
  long sum = 0;
  for (int i = 2; i < N - 2; i++) sum += vals[i];
  r.rawAdc = (int32_t)(sum / (N - 4));

  float vPin = ((float)constrain(r.rawAdc, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  r.voltagePin = constrain(vPin, 0.0f, MQ135_ADC_VREF);

  float vSens = r.voltagePin * MQ135_VOLTAGE_DIVIDER_RATIO;
  if (vSens < 0.05f) vSens = 0.05f;
  if (vSens >= MQ135_VCC_SENSOR) vSens = MQ135_VCC_SENSOR - 0.05f;
  r.voltageSensor = vSens;

  r.rsKohm = ((MQ135_VCC_SENSOR - vSens) / vSens) * MQ135_RL_KOHM;

  float envCorr = 1.0f - 0.0045f * (tempC - 20.0f) - 0.0020f * (humPct - 65.0f);
  envCorr = constrain(envCorr, 0.55f, 1.45f);
  float rsCorr = r.rsKohm / envCorr;

  float r0 = (sysCfg.mq135R0Kohm > 0.1f) ? sysCfg.mq135R0Kohm : MQ135_RO_DEFAULT_KOHM;
  r.rsR0Ratio  = rsCorr / r0;
  r.calibrated = sysCfg.mq135Calibrated;
  r.warmedUp   = (millis() >= sysCfg.warmupDurationMs);

  float estPpm = 116.602f * pow(constrain(r.rsR0Ratio, 0.08f, 10.0f), -2.769f);
  r.ppmEstimate = constrain(estPpm, GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);

  if (r.rawAdc <= 5 || r.rawAdc >= 4090) {
    r.healthState = SENSOR_FAIL;
  } else if (!r.warmedUp) {
    r.healthState = SENSOR_WARMING;
  } else {
    r.healthState = SENSOR_OK;
  }

  return r;
}

bool calibrateMq135CleanAir(float knownCleanAirRatio) {
  Mq135Reading r = readMq135Detailed(lastValidTemp, lastValidHum);
  if (r.rawAdc <= 10 || r.rawAdc >= 4085 || r.rsKohm <= 0.1f) return false;
  float ratio = (knownCleanAirRatio > 0.1f) ? knownCleanAirRatio : 1.0f;
  sysCfg.mq135R0Kohm     = r.rsKohm / ratio;
  sysCfg.mq135Calibrated = true;
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0,
                 "MQ-135 (D34) calibrado: R0=" + String(sysCfg.mq135R0Kohm, 2) + " kOhm.",
                 "MQ135");
  return true;
}

Mq135Reading readMq2Detailed(float tempC, float humPct) {
  Mq135Reading r;
  memset(&r, 0, sizeof(Mq135Reading));

  const int N = 12;
  int vals[N];
  for (int i = 0; i < N; i++) {
    vals[i] = analogRead(PIN_MQ2_AO);
  }
  for (int i = 0; i < N - 1; i++) {
    for (int j = i + 1; j < N; j++) {
      if (vals[j] < vals[i]) {
        int tmp = vals[i];
        vals[i] = vals[j];
        vals[j] = tmp;
      }
    }
  }
  long sum = 0;
  for (int i = 2; i < N - 2; i++) sum += vals[i];
  r.rawAdc = (int32_t)(sum / (N - 4));

  float vPin = ((float)constrain(r.rawAdc, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  r.voltagePin = constrain(vPin, 0.0f, MQ135_ADC_VREF);

  float vSens = r.voltagePin * MQ2_VOLTAGE_DIVIDER_RATIO;
  if (vSens < 0.05f) vSens = 0.05f;
  if (vSens >= MQ135_VCC_SENSOR) vSens = MQ135_VCC_SENSOR - 0.05f;
  r.voltageSensor = vSens;

  r.rsKohm = ((MQ135_VCC_SENSOR - vSens) / vSens) * MQ2_RL_KOHM;

  float envCorr = 1.0f - 0.0038f * (tempC - 20.0f) - 0.0018f * (humPct - 65.0f);
  envCorr = constrain(envCorr, 0.55f, 1.45f);
  float rsCorr = r.rsKohm / envCorr;

  float r0 = (sysCfg.mq2R0Kohm > 0.1f) ? sysCfg.mq2R0Kohm : MQ2_RO_DEFAULT_KOHM;
  r.rsR0Ratio  = rsCorr / r0;
  r.calibrated = sysCfg.mq2Calibrated;
  r.warmedUp   = (millis() >= sysCfg.warmupDurationMs);

  float estPpm = 35.0f * pow(constrain(r.rsR0Ratio, 0.08f, 10.0f), -2.35f);
  r.ppmEstimate = constrain(estPpm, GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);

  if (r.rawAdc <= 5 || r.rawAdc >= 4090) {
    r.healthState = SENSOR_FAIL;
  } else if (!r.warmedUp) {
    r.healthState = SENSOR_WARMING;
  } else {
    r.healthState = SENSOR_OK;
  }
  return r;
}

bool calibrateMq2CleanAir(float knownCleanAirRatio) {
  Mq135Reading r = readMq2Detailed(lastValidTemp, lastValidHum);
  if (r.rawAdc <= 10 || r.rawAdc >= 4085 || r.rsKohm <= 0.1f) return false;
  float ratio = (knownCleanAirRatio > 0.1f) ? knownCleanAirRatio : 1.0f;
  sysCfg.mq2R0Kohm     = r.rsKohm / ratio;
  sysCfg.mq2Calibrated = true;
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0, "MQ-2 (D32) calibrado: R0=" + String(sysCfg.mq2R0Kohm, 2) + " kOhm.", "MQ2");
  return true;
}

LdrReading readLdrDetailed() {
  LdrReading r;
  memset(&r, 0, sizeof(LdrReading));

  const int N = 12;
  int vals[N];
  for (int i = 0; i < N; i++) {
    vals[i] = analogRead(PIN_LDR_AO);
  }
  for (int i = 0; i < N - 1; i++) {
    for (int j = i + 1; j < N; j++) {
      if (vals[j] < vals[i]) {
        int tmp = vals[i];
        vals[i] = vals[j];
        vals[j] = tmp;
      }
    }
  }
  long sum = 0;
  for (int i = 2; i < N - 2; i++) sum += vals[i];
  r.rawAdc = (int32_t)(sum / (N - 4));

  float vPin = ((float)constrain(r.rawAdc, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  r.voltagePin = constrain(vPin, 0.0f, MQ135_ADC_VREF);

  // Topologia: 3V3 -> LDR -> NO (D35) -> 10 kOhm -> GND
  float vSafe = constrain(r.voltagePin, 0.01f, MQ135_ADC_VREF - 0.01f);
  r.resistanceKohm = LDR_SERIES_RESISTOR_KOHM * ((MQ135_ADC_VREF - vSafe) / vSafe);

  int32_t darkRef  = (sysCfg.ldrDarkRaw > 0 && sysCfg.ldrDarkRaw < 4050) ? sysCfg.ldrDarkRaw : LDR_DARK_RAW_DEFAULT;
  int32_t lightRef = (sysCfg.ldrLightRaw > darkRef + 100) ? sysCfg.ldrLightRaw : LDR_LIGHT_RAW_DEFAULT;

  float norm = (float)(r.rawAdc - darkRef) / (float)(lightRef - darkRef);
  norm = constrain(norm, 0.0f, 1.0f);
  r.lightPct = constrain(pow(norm, 1.8f) * 100.0f, 0.0f, 100.0f);
  r.luxEstimate = constrain(pow(norm, 2.2f) * 1000.0f, 0.0f, 5000.0f);
  r.healthState = SENSOR_OK;
  return r;
}

void calibrateLdrDark() {
  LdrReading r = readLdrDetailed();
  sysCfg.ldrDarkRaw = constrain(r.rawAdc, 50, 3900);
  if (sysCfg.ldrLightRaw <= sysCfg.ldrDarkRaw + 150) {
    sysCfg.ldrLightRaw = min((int32_t)4080, sysCfg.ldrDarkRaw + 800);
  }
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0, "LDR (D35) ponto ESCURO (0%) calibrado em ADC=" + String(sysCfg.ldrDarkRaw), "LDR");
}

void calibrateLdrLight() {
  LdrReading r = readLdrDetailed();
  sysCfg.ldrLightRaw = constrain(r.rawAdc, sysCfg.ldrDarkRaw + 150, 4090);
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0, "LDR (D35) ponto CLARO (100%) calibrado em ADC=" + String(sysCfg.ldrLightRaw), "LDR");
}

float getMq135BaselineRatio() {
  return mqBaselineRatio;
}

float getMq2BaselineRatio() {
  return mq2BaselineRatio;
}

void updateFastTiltMonitorNonBlocking() {
  unsigned long now = millis();
  int lowVotes = 0;
  for (int i = 0; i < 7; i++) {
    if (digitalRead(PIN_TILT_SW) == LOW) lowVotes++;
    delayMicroseconds(250);
  }
  bool curLogic = (lowVotes >= 5);

  if (curLogic != candidateTiltLogic) {
    candidateTiltLogic = curLogic;
    candidateSinceMs   = now;
  } else if ((now - candidateSinceMs) >= sysCfg.tiltDebounceMs && curLogic != lastStableTiltLogic) {
    bool prevLogic = lastStableTiltLogic;
    lastStableTiltLogic = curLogic;

    if (tiltWindowActive || (tiltCooldownUntilMs > 0 && (long)(now - tiltCooldownUntilMs) < 0)) {
      return;
    }

    bool isRepeated = (tiltLastChangeMs > 0 && (now - tiltLastChangeMs) <= 15000UL);

    tiltEventCount++;
    if (isRepeated) tiltRepeatedCount++;
    tiltLastChangeMs = now;

    String prevLabel = prevLogic ? "LOW(1)" : "HIGH(0)";
    String nextLabel = curLogic  ? "LOW(1)" : "HIGH(0)";

    if (sysCfg.tiltAlarmArmed) {
      if (!tiltWindowActive) {
        tiltActiveStartMs = now;
      }
      tiltWindowActive = true;
      tiltWindowEndMs  = now + TILT_ALARM_DURATION_MS;
      currentData.tilt_state = 1;

      String desc = "Mudanca de inclinacao SW-520D (D23) (" + prevLabel + " -> " + nextLabel + ") [ALARME INICIADO]" +
                    (isRepeated ? " [REPETIDO]" : "") + ".";

      recordMotionStart(now / 1000UL, isRepeated);
      logSystemEvent(EVT_MOTION, 2, desc, "SW520D", prevLabel, nextLabel);
      startTiltAlarm((TiltAlarmPattern)sysCfg.tiltAlarmPattern);
    } else {
      String desc = "Mudanca de inclinacao SW-520D (D23) (" + prevLabel + " -> " + nextLabel + ") [ALARME DESATIVADO].";
      logSystemEvent(EVT_MOTION, 0, desc, "SW520D", prevLabel, nextLabel);
    }
  }

  if (tiltWindowActive && ((long)(now - tiltWindowEndMs) >= 0 || !sysCfg.tiltAlarmArmed)) {
    uint32_t durSec = (now >= tiltActiveStartMs) ? (uint32_t)((now - tiltActiveStartMs) / 1000UL) : 4U;
    if (durSec == 0) durSec = 4U;

    tiltWindowActive    = false;
    tiltCooldownUntilMs = now + TILT_COOLDOWN_MS;
    tiltLastDurSec      = durSec;
    tiltAccumSec       += durSec;
    currentData.tilt_state = 0;

    stopTiltAlarm();
    recordMotionEnd(now / 1000UL, durSec);
    logSystemEvent(EVT_MOTION, 0,
                   "Alarme de inclinacao SW-520D (D23) encerrado.",
                   "SW520D");
  }
}

TiltMonitorState getTiltMonitorState() {
  unsigned long now = millis();
  TiltMonitorState st;
  st.active                 = tiltWindowActive && sysCfg.tiltAlarmArmed;
  st.rawLogicState          = lastStableTiltLogic;
  st.eventCount             = tiltEventCount;
  st.repeatedEventCount     = tiltRepeatedCount;
  st.accumulatedDurationSec = tiltAccumSec + (tiltWindowActive ? (uint32_t)((now - tiltActiveStartMs) / 1000UL) : 0U);
  st.currentEventStartUptime= tiltWindowActive ? (uint32_t)(tiltActiveStartMs / 1000UL) : 0U;
  st.lastEventDurationSec   = tiltLastDurSec;
  st.stateChangeMs          = tiltLastChangeMs;
  st.alarmWindowActive      = tiltWindowActive && sysCfg.tiltAlarmArmed;
  st.alarmRemainingMs       = (tiltWindowActive && sysCfg.tiltAlarmArmed && (long)(tiltWindowEndMs - now) > 0)
                              ? (uint32_t)(tiltWindowEndMs - now) : 0U;
  return st;
}

void setTiltAlarmPattern(TiltAlarmPattern pattern) {
  sysCfg.tiltAlarmPattern = (uint8_t)pattern;
  saveSystemConfig();
  if (tiltWindowActive && sysCfg.tiltAlarmArmed) {
    startTiltAlarm(pattern);
  }
  logSystemEvent(EVT_ALARM, 0,
                 String("Padrao de alarme de inclinacao SW-520D definido para: ") +
                 (pattern == TILT_PAT_COUNTDOWN ? "CONTAGEM_REGRESSIVA" : "AMBULANCIA"),
                 "SW520D");
}

void setTiltAlarmArmed(bool armed) {
  sysCfg.tiltAlarmArmed = armed;
  if (!armed) {
    tiltWindowActive = false;
    currentData.tilt_state = 0;
    stopTiltAlarm();
  } else if (armed && tiltWindowActive) {
    startTiltAlarm((TiltAlarmPattern)sysCfg.tiltAlarmPattern);
  }
  saveSystemConfig();
  logSystemEvent(EVT_ALARM, 1,
                 armed ? "Alarme de inclinacao SW-520D ATIVADO." : "Alarme de inclinacao SW-520D DESATIVADO.",
                 "SW520D");
}

void resetTiltCounters() {
  tiltEventCount    = 0;
  tiltRepeatedCount = 0;
  tiltAccumSec      = 0;
  tiltLastDurSec    = 0;
  logSystemEvent(EVT_MOTION, 0, "Contadores de inclinacao do SW-520D zerados.", "SW520D");
}

float calculateDewPoint(float tempC, float humPct) {
  float h = constrain(humPct, 1.0f, 100.0f);
  const float a = 17.625f;
  const float b = 243.04f;
  float alpha = log(h / 100.0f) + ((a * tempC) / (b + tempC));
  return (b * alpha) / (a - alpha);
}

float calculateHeatIndex(float tempC, float humPct) {
  if (tempC < 26.7f || humPct < 40.0f) return tempC;
  float tf = tempC * 1.8f + 32.0f;
  float rh = humPct;
  float hiF = -42.379f + 2.04901523f * tf + 10.14333127f * rh
              - 0.22475541f * tf * rh - 0.00683783f * tf * tf
              - 0.05481717f * rh * rh + 0.00122874f * tf * tf * rh
              + 0.00085282f * tf * rh * rh - 0.00000199f * tf * tf * rh * rh;
  return (hiF - 32.0f) / 1.8f;
}

float calculateThermalComfortIndex(float tempC, float humPct) {
  return tempC - (0.55f - 0.0055f * humPct) * (tempC - 14.5f);
}

static float updateThermalRate(float tempC, uint32_t upSec) {
  if (tempHistoryCount < THERMAL_WINDOW_SAMPLES) {
    tempHistory[tempHistoryCount++] = {tempC, upSec};
  } else {
    for (int i = 0; i < THERMAL_WINDOW_SAMPLES - 1; i++) {
      tempHistory[i] = tempHistory[i + 1];
    }
    tempHistory[THERMAL_WINDOW_SAMPLES - 1] = {tempC, upSec};
  }
  if (tempHistoryCount < 3) return 0.0f;
  uint32_t dt = tempHistory[tempHistoryCount - 1].uptimeSec - tempHistory[0].uptimeSec;
  if (dt < 10) return 0.0f;
  return ((tempHistory[tempHistoryCount - 1].temp - tempHistory[0].temp) / (float)dt) * 60.0f;
}

static int32_t readAdcFastAvg4(uint8_t pin) {
  int a = analogRead(pin);
  int b = analogRead(pin);
  int c = analogRead(pin);
  int d = analogRead(pin);
  int mn = min(min(a, b), min(c, d));
  int mx = max(max(a, b), max(c, d));
  return (int32_t)((a + b + c + d - mn - mx) / 2);
}

void updateFastOfflineTelemetryNonBlocking() {
  static unsigned long lastFastMs = 0;
  unsigned long now = millis();
  if ((now - lastFastMs) < 500UL) return;
  lastFastMs = now;

  if (!Serial) return;

  float t = lastValidTemp;
  float h = lastValidHum;

  int32_t raw1 = readAdcFastAvg4(PIN_MQ135_AO);
  float vPin1 = ((float)constrain(raw1, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  float vSens1 = constrain(vPin1 * MQ135_VOLTAGE_DIVIDER_RATIO, 0.05f, MQ135_VCC_SENSOR - 0.05f);
  float rs1 = ((MQ135_VCC_SENSOR - vSens1) / vSens1) * MQ135_RL_KOHM;
  float r0_1 = (sysCfg.mq135R0Kohm > 0.1f) ? sysCfg.mq135R0Kohm : MQ135_RO_DEFAULT_KOHM;
  float ratio1 = rs1 / r0_1;
  float ppm1 = constrain(116.602f * pow(constrain(ratio1, 0.08f, 10.0f), -2.769f), GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);

  int32_t raw2 = readAdcFastAvg4(PIN_MQ2_AO);
  float vPin2 = ((float)constrain(raw2, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  float vSens2 = constrain(vPin2 * MQ2_VOLTAGE_DIVIDER_RATIO, 0.05f, MQ135_VCC_SENSOR - 0.05f);
  float rs2 = ((MQ135_VCC_SENSOR - vSens2) / vSens2) * MQ2_RL_KOHM;
  float r0_2 = (sysCfg.mq2R0Kohm > 0.1f) ? sysCfg.mq2R0Kohm : MQ2_RO_DEFAULT_KOHM;
  float ratio2 = rs2 / r0_2;
  float ppm2 = constrain(35.0f * pow(constrain(ratio2, 0.08f, 10.0f), -2.35f), GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);

  int32_t rawL = readAdcFastAvg4(PIN_LDR_AO);
  float vPinL = ((float)constrain(rawL, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  float vSafeL = constrain(vPinL, 0.01f, MQ135_ADC_VREF - 0.01f);
  float rLdr = LDR_SERIES_RESISTOR_KOHM * ((MQ135_ADC_VREF - vSafeL) / vSafeL);

  int32_t dRef = (sysCfg.ldrDarkRaw > 0 && sysCfg.ldrDarkRaw < 4050) ? sysCfg.ldrDarkRaw : LDR_DARK_RAW_DEFAULT;
  int32_t lRef = (sysCfg.ldrLightRaw > dRef + 100) ? sysCfg.ldrLightRaw : LDR_LIGHT_RAW_DEFAULT;
  float normL = constrain((float)(rawL - dRef) / (float)(lRef - dRef), 0.0f, 1.0f);
  float pctL = constrain(pow(normL, 1.8f) * 100.0f, 0.0f, 100.0f);
  float luxL = constrain(pow(normL, 2.2f) * 1000.0f, 0.0f, 5000.0f);

  currentData.uptime_sec    = now / 1000UL;
  currentData.mq135_raw     = raw1;
  currentData.mq135_voltage = vPin1;
  currentData.mq135_rs_kohm = rs1;
  currentData.mq135_ratio   = ratio1;
  currentData.mq135_ppm_est = ppm1;
  currentData.mq2_raw       = raw2;
  currentData.mq2_voltage   = vPin2;
  currentData.mq2_rs_kohm   = rs2;
  currentData.mq2_ratio     = ratio2;
  currentData.mq2_ppm_est   = ppm2;
  currentData.ldr_raw       = rawL;
  currentData.ldr_voltage   = vPinL;
  currentData.ldr_pct       = pctL;
  currentData.ldr_lux_est   = luxL;
  currentData.servo_angle   = getServoAngle();
  currentData.free_heap     = ESP.getFreeHeap();

  if (Serial.availableForWrite() >= 220) {
    Serial.printf("USB_JSON_FAST:{\"uptime_ms\":%lu,\"temperature\":%.2f,\"humidity\":%.2f,\"dew_point\":%.2f,\"mq_raw\":%ld,\"mq_voltage\":%.3f,\"mq_ratio\":%.3f,\"mq_ppm_est\":%.1f,\"mq2_raw\":%ld,\"mq2_voltage\":%.3f,\"mq2_ratio\":%.3f,\"mq2_ppm_est\":%.1f,\"ldr_raw\":%ld,\"ldr_voltage\":%.3f,\"ldr_kohm\":%.2f,\"ldr_pct\":%.1f,\"ldr_lux_est\":%.1f,\"tilt_logic\":%d,\"tilt_active\":%d,\"tilt_events\":%lu,\"servo_angle\":%u,\"free_heap\":%lu,\"risk_name\":\"%s\"}\n",
                  (unsigned long)now,
                  t,
                  h,
                  currentData.dew_point,
                  (long)raw1,
                  vPin1,
                  ratio1,
                  ppm1,
                  (long)raw2,
                  vPin2,
                  ratio2,
                  ppm2,
                  (long)rawL,
                  vPinL,
                  rLdr,
                  pctL,
                  luxL,
                  (int)lastStableTiltLogic,
                  (int)currentData.tilt_state,
                  (unsigned long)tiltEventCount,
                  (unsigned int)getServoAngle(),
                  (unsigned long)currentData.free_heap,
                  getRiskLevelName((RiskLevel)currentData.risk_level));
  }
  yield();
}

void executePeriodicSampling10s() {
  unsigned long now = millis();
  uint32_t upSec = now / 1000UL;

  triggerBlueSamplePulse(150);
  triggerCollectionBeepNonBlocking();

  float t = lastValidTemp;
  float h = lastValidHum;
  bool dhtOk = readDhtNonBlockingSafe(t, h);

  Mq135Reading mq = readMq135Detailed(t, h);
  Mq135Reading mq2 = readMq2Detailed(t, h);
  LdrReading ldr = readLdrDetailed();

  if (mq2.warmedUp && mq2.healthState == SENSOR_OK) {
    if (!mq2BaselineInitialized) {
      mq2BaselineRatio = mq2.rsR0Ratio;
      mq2BaselineInitialized = true;
    } else if (mq2.rsR0Ratio >= 0.65f) {
      mq2BaselineRatio = (0.04f * mq2.rsR0Ratio) + (0.96f * mq2BaselineRatio);
    }
  }

  if (mq.warmedUp && mq.healthState == SENSOR_OK) {
    if (!mqBaselineInitialized) {
      mqBaselineRatio     = mq.rsR0Ratio;
      mqBaselineInitialized = true;
    } else if (mq.rsR0Ratio >= 0.65f) {
      mqBaselineRatio = (0.04f * mq.rsR0Ratio) + (0.96f * mqBaselineRatio);
    }
  }

  float dtRate = updateThermalRate(t, upSec);

  if (t >= sysCfg.tempAlertC || fabs(dtRate) >= sysCfg.thermalRateTrigger) {
    if (thermalPersistCnt < 250) thermalPersistCnt++;
  } else {
    thermalPersistCnt = 0;
  }

  if (mq.warmedUp && (mq.rsR0Ratio <= sysCfg.gasAlertRatio || mq.ppmEstimate >= sysCfg.gasAlertThresholdPpm * 0.75f)) {
    if (gasPersistCnt < 250) gasPersistCnt++;
  } else {
    gasPersistCnt = 0;
  }

  bool activeTiltAlarm = (tiltWindowActive && sysCfg.tiltAlarmArmed);

  AtalaiaModel::ClassifierInput cIn;
  cIn.temperature         = t;
  cIn.humidity            = h;
  cIn.dewPoint            = calculateDewPoint(t, h);
  cIn.dtRatePerMin        = dtRate;
  cIn.mqRatio             = mq.rsR0Ratio;
  cIn.mqPpmEst            = mq.ppmEstimate;
  cIn.mqBaselineRatio     = mqBaselineRatio;
  cIn.mqWarmupComplete    = mq.warmedUp;
  cIn.tiltActive          = activeTiltAlarm;
  cIn.dhtHealth           = dhtHealthState;
  cIn.mqHealth            = mq.healthState;
  cIn.thermalPersistCount = thermalPersistCnt;
  cIn.gasPersistCount     = gasPersistCnt;
  cIn.mq2Ratio            = mq2.rsR0Ratio;
  cIn.mq2PpmEst           = mq2.ppmEstimate;
  cIn.mq2Health           = mq2.healthState;

  AtalaiaModel::ClassifierOutput cOut = AtalaiaModel::evaluate(cIn);

  bool mq135High = (mq.healthState == SENSOR_OK && mq.ppmEstimate >= sysCfg.gasAlertThresholdPpm);
  bool mq2High   = (mq2.healthState == SENSOR_OK && mq2.ppmEstimate >= sysCfg.mq2AlertThresholdPpm);
  bool mq135Safe = (mq.healthState != SENSOR_OK || mq.ppmEstimate < (sysCfg.gasAlertThresholdPpm - sysCfg.gasHysteresisPpm));
  bool mq2Safe   = (mq2.healthState != SENSOR_OK || mq2.ppmEstimate < (sysCfg.mq2AlertThresholdPpm - sysCfg.gasHysteresisPpm));

  if (mq.warmedUp && (mq135High || mq2High)) {
    gasAlarmLatched = true;
  } else if (mq135Safe && mq2Safe) {
    gasAlarmLatched = false;
  }

  if (t >= sysCfg.tempCriticalC) {
    thermAlarmLatched = true;
  } else if (t < (sysCfg.tempCriticalC - sysCfg.tempHysteresisC)) {
    thermAlarmLatched = false;
  }

  if (gasAlarmLatched) {
    startGasAlarm();
    cOut.risk = RISK_CRITICO;
  } else {
    stopGasAlarm();
  }

  if (thermAlarmLatched) {
    startThermalAlarm();
    cOut.risk = RISK_CRITICO;
  } else {
    stopThermalAlarm();
  }

  SystemHealth sysH = getSystemHealth();
  time_t nowEpoch = 0;
  uint32_t unixTs = 0;
  if (ntpSynced) {
    time(&nowEpoch);
    if (nowEpoch > 1700000000) unixTs = (uint32_t)nowEpoch;
  }

  uint8_t connFlags = 0;
  if (WiFi.status() == WL_CONNECTED) connFlags |= (1 << 0);
  if ((WiFi.getMode() & WIFI_AP) != 0) connFlags |= (1 << 1);
  if (ntpSynced) connFlags |= (1 << 2);
  if (sysCfg.mq135Calibrated) connFlags |= (1 << 3);

  SensorData s;
  memset(&s, 0, sizeof(SensorData));
  s.unix_timestamp   = unixTs;
  s.uptime_sec       = upSec;
  s.temperature      = t;
  s.humidity         = h;
  s.heat_index       = calculateHeatIndex(t, h);
  s.dew_point        = cIn.dewPoint;
  s.temp_rate_minute = dtRate;
  s.mq135_raw        = mq.rawAdc;
  s.mq135_voltage    = mq.voltagePin;
  s.mq135_rs_kohm    = mq.rsKohm;
  s.mq135_ratio      = mq.rsR0Ratio;
  s.mq135_ppm_est    = mq.ppmEstimate;
  s.mq2_raw          = mq2.rawAdc;
  s.mq2_voltage      = mq2.voltagePin;
  s.mq2_rs_kohm      = mq2.rsKohm;
  s.mq2_ratio        = mq2.rsR0Ratio;
  s.mq2_ppm_est      = mq2.ppmEstimate;
  s.mq2_state        = mq2.healthState;
  s.servo_angle      = getServoAngle();
  s.ldr_raw          = ldr.rawAdc;
  s.ldr_voltage      = ldr.voltagePin;
  s.ldr_pct          = ldr.lightPct;
  s.ldr_lux_est      = ldr.luxEstimate;
  s.ldr_state        = ldr.healthState;
  s.cpu_temp         = sysH.cpuTemperature;
  s.free_heap        = sysH.freeHeap;
  s.wifi_rssi        = sysH.wifiRssi;
  s.dht_state        = dhtHealthState;
  s.mq_state         = mq.healthState;
  s.tilt_state       = activeTiltAlarm ? 1 : 0;
  s.risk_level       = (uint8_t)cOut.risk;
  s.classifier_state = (uint8_t)cOut.state;
  s.conn_flags       = connFlags;
  s.actuators_mask   = getActuatorsStateMask();

  if (dhtOk && mq.healthState != SENSOR_FAIL) {
    s.data_quality = DATA_VALID;
  } else if (dhtHealthState == SENSOR_FAIL) {
    s.data_quality = DATA_INVALID;
  } else {
    s.data_quality = DATA_SUSPECT;
  }

  s.sample_seq = ringMeta.next_sample_seq;
  currentData = s;
  appendSampleToStorage(s);

  Serial.printf("USB_JSON:{\"sample_seq\":%lu,\"uptime_sec\":%lu,\"temperature\":%.2f,\"humidity\":%.2f,\"mq_raw\":%ld,\"mq_voltage\":%.3f,\"mq_rs_kohm\":%.2f,\"mq_ratio\":%.3f,\"mq_ppm_est\":%.1f,\"mq2_raw\":%ld,\"mq2_voltage\":%.3f,\"mq2_rs_kohm\":%.2f,\"mq2_ratio\":%.3f,\"mq2_ppm_est\":%.1f,\"ldr_raw\":%ld,\"ldr_voltage\":%.3f,\"ldr_pct\":%.1f,\"ldr_lux_est\":%.1f,\"tilt_logic\":%d,\"tilt_active\":%d,\"tilt_events\":%lu,\"tilt_armed\":%d,\"tilt_sound\":%d,\"collection_beep\":%d,\"night_mute\":%d,\"buzzer_muted\":%d,\"servo_angle\":%u,\"cpu_temp\":%.1f,\"free_heap\":%lu,\"wifi_rssi\":%d,\"risk_name\":\"%s\",\"classifier\":\"%s\"}\n",
                (unsigned long)currentData.sample_seq,
                (unsigned long)currentData.uptime_sec,
                currentData.temperature,
                currentData.humidity,
                (long)currentData.mq135_raw,
                currentData.mq135_voltage,
                currentData.mq135_rs_kohm,
                currentData.mq135_ratio,
                currentData.mq135_ppm_est,
                (long)currentData.mq2_raw,
                currentData.mq2_voltage,
                currentData.mq2_rs_kohm,
                currentData.mq2_ratio,
                currentData.mq2_ppm_est,
                (long)currentData.ldr_raw,
                currentData.ldr_voltage,
                currentData.ldr_pct,
                currentData.ldr_lux_est,
                (int)lastStableTiltLogic,
                (int)currentData.tilt_state,
                (unsigned long)tiltEventCount,
                (int)sysCfg.tiltAlarmArmed,
                (int)sysCfg.tiltSoundEnabled,
                (int)sysCfg.collectionBeepEnabled,
                (int)sysCfg.nightMuteEnabled,
                (int)isBuzzerSilenced(),
                (unsigned int)getServoAngle(),
                currentData.cpu_temp,
                (unsigned long)currentData.free_heap,
                (int)currentData.wifi_rssi,
                getRiskLevelName((RiskLevel)currentData.risk_level),
                AtalaiaModel::getStateName((ClassifierState)currentData.classifier_state));
}
'''


def main():
    os.makedirs(FW_DIR, exist_ok=True)
    with open(SENSORS_CPP_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(SENSORS_CPP_FULL.lstrip("\n"))
    print(f"[OK] Sensors.cpp restaurado e compilavel em: {SENSORS_CPP_PATH}")
    print("[PROXIMO PASSO] Execute novamente aj13.py (para atualizar UI/Vercel/guia) e compile no Arduino IDE!")


if __name__ == "__main__":
    main()