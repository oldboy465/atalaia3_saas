import os

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW_DIR = os.path.join(ROOT, "firmware", "atalaia3_saas")
SQL_DIR = os.path.join(ROOT, "sql")
SAAS_DIR = os.path.join(ROOT, "saas_vercel")


def read_utf8(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"[ERRO] Arquivo ausente: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_utf8(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print(f"[OK] Gravado: {os.path.relpath(path, ROOT)}")


def patch_idempotent(path, marker, old, new, label):
    """Aplica substituicao apenas se 'marker' ainda nao estiver presente."""
    content = read_utf8(path)
    if marker in content:
        print(f"[SKIP/OK] {label} ja atualizado.")
        return
    if old not in content:
        raise RuntimeError(f"[ERRO] Trecho alvo nao encontrado em {label}:\n{old[:200]}")
    content = content.replace(old, new, 1)
    write_utf8(path, content)


def update_config_h():
    path = os.path.join(FW_DIR, "Config.h")

    patch_idempotent(
        path,
        "#define PIN_LDR_AO                D35",
        """#ifndef D27
  #define D27 27
#endif
#ifndef D34
  #define D34 34
#endif
#ifndef D35
  #define D35 35
#endif

#define STATION_ID_DEFAULT        "ATALAIA-03"
#define FIRMWARE_VERSION_STR      "6.0.0-SAAS"
#define SAMPLE_INTERVAL_MS        10000UL
#define SAMPLE_INTERVAL_SEC       10U
#define TILT_ALARM_DURATION_MS    3500UL
#define TILT_COOLDOWN_MS          8000UL

// Pinagem original preservada
#define PIN_DHT                   D4
#define PIN_MQ135_AO              D34
#define PIN_MQ2_AO                D35
#define PIN_SERVO_SG90            D13
#define PIN_TILT_SW               D23
#define PIN_BUZZER_5V             D14
#define PIN_LED_VERDE             D25
#define PIN_LED_AZUL              D26
#define PIN_LED_VERMELHO          D27""",
        """#ifndef D27
  #define D27 27
#endif
#ifndef D32
  #define D32 32
#endif
#ifndef D34
  #define D34 34
#endif
#ifndef D35
  #define D35 35
#endif

#define STATION_ID_DEFAULT        "ATALAIA-03"
#define FIRMWARE_VERSION_STR      "6.2.0-SAAS"
#define SAMPLE_INTERVAL_MS        10000UL
#define SAMPLE_INTERVAL_SEC       10U
#define TILT_ALARM_DURATION_MS    3500UL
#define TILT_COOLDOWN_MS          8000UL

// Pinagem Dxx consolidada (ADC1 compativel com Wi-Fi ativo)
#define PIN_DHT                   D4
#define PIN_MQ135_AO              D34
#define PIN_MQ2_AO                D32
#define PIN_LDR_AO                D35
#define PIN_SERVO_SG90            D13
#define PIN_TILT_SW               D23
#define PIN_BUZZER_5V             D14
#define PIN_LED_VERDE             D25
#define PIN_LED_AZUL              D26
#define PIN_LED_VERMELHO          D27""",
        "Config.h (pinagem D32/D34/D35)"
    )

    patch_idempotent(
        path,
        "#define MQ135_VOLTAGE_DIVIDER_RATIO 1.603f",
        """#define MQ135_VOLTAGE_DIVIDER_RATIO 2.0f
#define MQ135_ADC_MAX               4095.0f
#define MQ135_ADC_VREF              3.3f
#define MQ135_VCC_SENSOR            5.0f
#define MQ135_RL_KOHM               10.0f
#define MQ135_RO_DEFAULT_KOHM       3.6f
#define MQ2_VOLTAGE_DIVIDER_RATIO   2.0f
#define MQ2_RL_KOHM                 5.0f
#define MQ2_RO_DEFAULT_KOHM         9.8f""",
        """// Divisor resistivo: 6,03 kOhm (4k7 + 1k + 330R) serie / 10 kOhm GND -> fator 1.603f
#define MQ135_VOLTAGE_DIVIDER_RATIO 1.603f
#define MQ135_ADC_MAX               4095.0f
#define MQ135_ADC_VREF              3.3f
#define MQ135_VCC_SENSOR            5.0f
#define MQ135_RL_KOHM               10.0f
#define MQ135_RO_DEFAULT_KOHM       14.5f
#define MQ2_VOLTAGE_DIVIDER_RATIO   1.603f
#define MQ2_RL_KOHM                 10.0f
#define MQ2_RO_DEFAULT_KOHM         11.5f
#define LDR_SERIES_RESISTOR_KOHM    10.0f""",
        "Config.h (divisores 1.603f e LDR)"
    )

    patch_idempotent(
        path,
        "#define PWM_RES_SERVO_BITS          14",
        """#define PWM_FREQ_SERVO              50
#define PWM_RES_SERVO_BITS          16
#define SERVO_MIN_US                550
#define SERVO_MAX_US                2400""",
        """#define PWM_FREQ_SERVO              50
#define PWM_RES_SERVO_BITS          14
#define SERVO_MIN_US                550
#define SERVO_MAX_US                2400""",
        "Config.h (SG90 14-bit)"
    )

    patch_idempotent(
        path,
        "float    ldr_lux_est;",
        """  uint8_t  mq2_state;
  uint8_t  servo_angle;

  float    cpu_temp;""",
        """  uint8_t  mq2_state;
  uint8_t  servo_angle;

  int32_t  ldr_raw;
  float    ldr_voltage;
  float    ldr_pct;
  float    ldr_lux_est;
  uint8_t  ldr_state;

  float    cpu_temp;""",
        "Config.h (SensorData LDR)"
    )

    patch_idempotent(
        path,
        "int16_t  servoTrimUs;",
        """  uint8_t  servoDefaultAngle;
  bool     servoAutoAlertSweep;""",
        """  uint8_t  servoDefaultAngle;
  bool     servoAutoAlertSweep;
  int16_t  servoTrimUs;""",
        "Config.h (SystemConfig servoTrimUs)"
    )


def update_actuators():
    h_path = os.path.join(FW_DIR, "Actuators.h")
    patch_idempotent(
        h_path,
        "void setServoTrimUs(int16_t trimUs);",
        """// Controle do Servo Motor SG90 (Pino D13)
void setServoAngle(uint8_t angle, bool logEvt = true);
uint8_t getServoAngle();
void triggerServoSweepTest(uint32_t durationMs = 3000);
void setServoAutoAlertEnabled(bool enabled);""",
        """// Controle do Servo Motor SG90 (Pino D13 - LEDC 14-bit @ 50 Hz)
void setServoAngle(uint8_t angle, bool logEvt = true);
uint8_t getServoAngle();
uint32_t getServoLastPulseUs();
void setServoTrimUs(int16_t trimUs);
void triggerServoSweepTest(uint32_t durationMs = 3000);
void setServoAutoAlertEnabled(bool enabled);""",
        "Actuators.h"
    )

    cpp_path = os.path.join(FW_DIR, "Actuators.cpp")
    patch_idempotent(
        cpp_path,
        "static uint32_t      currentServoPulseUs = 1475;",
        """// Estado do Servo Motor SG90 (D13 - Timer 2 exclusivo)
static uint8_t       currentServoAngle = 90;
static bool          servoSweepActive  = false;
static unsigned long servoSweepEndMs   = 0;
static unsigned long lastServoStepMs   = 0;
static unsigned long servoHoldUntilMs  = 0;
static int           servoSweepDir     = 15;""",
        """// Estado do Servo Motor SG90 (D13 - LEDC Ch 4 exclusivo, 14 bits @ 50 Hz)
static uint8_t       currentServoAngle  = 90;
static uint32_t      currentServoPulseUs = 1475;
static bool          servoSweepActive   = false;
static unsigned long servoSweepEndMs    = 0;
static unsigned long lastServoStepMs    = 0;
static int           servoSweepDir      = 15;""",
        "Actuators.cpp (vars servo)"
    )

    patch_idempotent(
        cpp_path,
        "void setServoTrimUs(int16_t trimUs)",
        """static void writeServoPulseUs(uint32_t pulseUs) {
  uint32_t clampedUs = constrain(pulseUs, (uint32_t)SERVO_MIN_US, (uint32_t)SERVO_MAX_US);
  uint32_t duty = (clampedUs * 65535UL) / 20000UL;
#if ESP_ARDUINO_VERSION >= ESP_ARDUINO_VERSION_VAL(3, 0, 0)
  ledcWrite(PIN_SERVO_SG90, duty);
#else
  ledcWrite(LEDC_CH_SERVO_SG90, duty);
#endif
}

void setServoAngle(uint8_t angle, bool logEvt) {
  uint8_t safeAngle = (uint8_t)constrain((int)angle, 0, 180);
  currentServoAngle = safeAngle;
  servoSweepActive = false;
  servoHoldUntilMs = millis() + 650UL;
  uint32_t pulseUs = SERVO_MIN_US + (((uint32_t)safeAngle * (SERVO_MAX_US - SERVO_MIN_US)) / 180UL);
  writeServoPulseUs(pulseUs);
  if (logEvt) {
    logSystemEvent(EVT_SYSTEM, 0, "Servo SG90 (D13) posicionado em " + String(safeAngle) + " graus.", "SERVO");
  }
}

uint8_t getServoAngle() {
  return currentServoAngle;
}""",
        """static void writeServoPulseUs(uint32_t pulseUs) {
  int32_t adjusted = (int32_t)pulseUs + (int32_t)sysCfg.servoTrimUs;
  uint32_t clampedUs = (uint32_t)constrain(adjusted, (int32_t)500, (int32_t)2500);
  currentServoPulseUs = clampedUs;
  // 14-bit resolution (max 16383) @ 50 Hz (periodo 20000 us)
  const uint32_t maxDuty = (1UL << PWM_RES_SERVO_BITS) - 1UL;
  uint32_t duty = (clampedUs * maxDuty) / 20000UL;
#if ESP_ARDUINO_VERSION >= ESP_ARDUINO_VERSION_VAL(3, 0, 0)
  ledcWrite(PIN_SERVO_SG90, duty);
#else
  ledcWrite(LEDC_CH_SERVO_SG90, duty);
#endif
}

void setServoAngle(uint8_t angle, bool logEvt) {
  uint8_t safeAngle = (uint8_t)constrain((int)angle, 0, 180);
  currentServoAngle = safeAngle;
  servoSweepActive = false;
  uint32_t pulseUs = SERVO_MIN_US + (((uint32_t)safeAngle * (SERVO_MAX_US - SERVO_MIN_US)) / 180UL);
  writeServoPulseUs(pulseUs);
  if (logEvt) {
    logSystemEvent(EVT_SYSTEM, 0,
                   "Servo SG90 (D13) posicionado em " + String(safeAngle) + " graus (" + String(currentServoPulseUs) + " us).",
                   "SERVO");
  }
}

uint8_t getServoAngle() {
  return currentServoAngle;
}

uint32_t getServoLastPulseUs() {
  return currentServoPulseUs;
}

void setServoTrimUs(int16_t trimUs) {
  sysCfg.servoTrimUs = (int16_t)constrain((int)trimUs, -250, 250);
  setServoAngle(currentServoAngle, false);
  logSystemEvent(EVT_SYSTEM, 0, "Trim do Servo SG90 (D13) ajustado para " + String(sysCfg.servoTrimUs) + " us.", "SERVO");
}""",
        "Actuators.cpp (funcoes servo)"
    )

    patch_idempotent(
        cpp_path,
        "uint32_t pUs = SERVO_MIN_US + (((uint32_t)safeAng",
        """  if (servoSweepActive) {
    if (now >= servoSweepEndMs) {
      servoSweepActive = false;
      setServoAngle(sysCfg.servoDefaultAngle > 180 ? 90 : sysCfg.servoDefaultAngle, false);
    } else if (now - lastServoStepMs >= 160UL) {
      lastServoStepMs = now;
      int nextAng = (int)currentServoAngle + servoSweepDir;
      if (nextAng >= 170) { nextAng = 170; servoSweepDir = -20; }
      if (nextAng <= 10)  { nextAng = 10;  servoSweepDir = 20; }
      setServoAngle((uint8_t)nextAng, false);
    }
  } else if (servoHoldUntilMs > 0 && now < servoHoldUntilMs) {
    uint32_t pulseUs = SERVO_MIN_US + (((uint32_t)currentServoAngle * (SERVO_MAX_US - SERVO_MIN_US)) / 180UL);
    writeServoPulseUs(pulseUs);
  } else if (sysCfg.servoAutoAlertSweep && criticalOrAlert) {""",
        """  if (servoSweepActive) {
    if (now >= servoSweepEndMs) {
      servoSweepActive = false;
      setServoAngle(sysCfg.servoDefaultAngle > 180 ? 90 : sysCfg.servoDefaultAngle, false);
    } else if (now - lastServoStepMs >= 180UL) {
      lastServoStepMs = now;
      int nextAng = (int)currentServoAngle + servoSweepDir;
      if (nextAng >= 170) { nextAng = 170; servoSweepDir = -20; }
      if (nextAng <= 10)  { nextAng = 10;  servoSweepDir = 20; }
      uint8_t safeAng = (uint8_t)constrain(nextAng, 0, 180);
      currentServoAngle = safeAng;
      uint32_t pUs = SERVO_MIN_US + (((uint32_t)safeAng * (SERVO_MAX_US - SERVO_MIN_US)) / 180UL);
      writeServoPulseUs(pUs);
    }
  } else if (sysCfg.servoAutoAlertSweep && criticalOrAlert) {""",
        "Actuators.cpp (loop servo)"
    )


def update_sensors():
    h_path = os.path.join(FW_DIR, "Sensors.h")
    patch_idempotent(
        h_path,
        "struct LdrReading",
        """struct Mq135Reading {
  int32_t rawAdc;
  float   voltagePin;     // Tensão estimada no pino D34 (<= 3.3V)
  float   voltageSensor;  // Tensão estimada antes do divisor resistivo
  float   rsKohm;         // Resistência estimada do elemento sensor
  float   rsR0Ratio;      // Razão Rs / R0
  float   ppmEstimate;    // Estimativa experimental (não certificada)
  bool    calibrated;
  bool    warmedUp;
  uint8_t healthState;
};""",
        """struct Mq135Reading {
  int32_t rawAdc;
  float   voltagePin;     // Tensão no pino ADC1 (<= 3.3V)
  float   voltageSensor;  // Tensão reconstituída pelo divisor 1.603f
  float   rsKohm;         // Resistência estimada do elemento sensor
  float   rsR0Ratio;      // Razão Rs / R0
  float   ppmEstimate;    // Estimativa experimental (não certificada)
  bool    calibrated;
  bool    warmedUp;
  uint8_t healthState;
};

struct LdrReading {
  int32_t rawAdc;
  float   voltagePin;     // Tensão no pino D35 (0.0 a 3.3V)
  float   resistanceKohm; // Resistência estimada do LDR (divisor 10k para GND)
  float   lightPct;       // Luminosidade relativa (0 a 100%)
  float   luxEstimate;    // Estimativa relativa em lux
  uint8_t healthState;
};""",
        "Sensors.h (LdrReading)"
    )

    patch_idempotent(
        h_path,
        "LdrReading readLdrDetailed();",
        """// Controles e consultas do MQ-135 (D34) e MQ-2 (D35)
Mq135Reading readMq135Detailed(float tempC, float humPct);
Mq135Reading readMq2Detailed(float tempC, float humPct);
bool calibrateMq135CleanAir(float knownCleanAirRatio = 1.0f);
bool calibrateMq2CleanAir(float knownCleanAirRatio = 1.0f);
float getMq135BaselineRatio();
float getMq2BaselineRatio();""",
        """// Controles e consultas do MQ-135 (D34), MQ-2 (D32) e LDR (D35)
Mq135Reading readMq135Detailed(float tempC, float humPct);
Mq135Reading readMq2Detailed(float tempC, float humPct);
LdrReading readLdrDetailed();
bool calibrateMq135CleanAir(float knownCleanAirRatio = 1.0f);
bool calibrateMq2CleanAir(float knownCleanAirRatio = 1.0f);
float getMq135BaselineRatio();
float getMq2BaselineRatio();""",
        "Sensors.h (readLdrDetailed)"
    )

    cpp_path = os.path.join(FW_DIR, "Sensors.cpp")
    patch_idempotent(
        cpp_path,
        "analogSetPinAttenuation(PIN_LDR_AO, ADC_11db);",
        """  analogReadResolution(12);
  analogSetPinAttenuation(PIN_MQ135_AO, ADC_11db);
  pinMode(PIN_MQ135_AO, INPUT);
  analogSetPinAttenuation(PIN_MQ2_AO, ADC_11db);
  pinMode(PIN_MQ2_AO, INPUT);""",
        """  analogReadResolution(12);
  analogSetPinAttenuation(PIN_MQ135_AO, ADC_11db);
  pinMode(PIN_MQ135_AO, INPUT);
  analogSetPinAttenuation(PIN_MQ2_AO, ADC_11db);
  pinMode(PIN_MQ2_AO, INPUT);
  analogSetPinAttenuation(PIN_LDR_AO, ADC_11db);
  pinMode(PIN_LDR_AO, INPUT);""",
        "Sensors.cpp (ADC1 PIN_LDR_AO)"
    )

    patch_idempotent(
        cpp_path,
        "MQ135=D34, MQ2=D32, LDR=D35",
        """  logSystemEvent(EVT_SENSOR, 0,
                 String("Sensores inicializados: DHT=") + getDhtTypeLabel() +
                 " (D4), MQ135=D34, MQ2=D35, SW520D=D23, SG90=D13, BUZZER=D14.",
                 "SENSORS");""",
        """  logSystemEvent(EVT_SENSOR, 0,
                 String("Sensores inicializados: DHT=") + getDhtTypeLabel() +
                 " (D4), MQ135=D34, MQ2=D32, LDR=D35, SW520D=D23, SG90=D13, BUZZER=D14.",
                 "SENSORS");""",
        "Sensors.cpp (log pinagem)"
    )

    patch_idempotent(
        cpp_path,
        "LdrReading readLdrDetailed()",
        """bool calibrateMq2CleanAir(float knownCleanAirRatio) {
  Mq135Reading r = readMq2Detailed(lastValidTemp, lastValidHum);
  if (r.rawAdc <= 10 || r.rawAdc >= 4085 || r.rsKohm <= 0.1f) return false;
  float ratio = (knownCleanAirRatio > 0.1f) ? knownCleanAirRatio : 1.0f;
  sysCfg.mq2R0Kohm     = r.rsKohm / ratio;
  sysCfg.mq2Calibrated = true;
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0, "MQ-2 (D35) calibrado: R0=" + String(sysCfg.mq2R0Kohm, 2) + " kOhm.", "MQ2");
  return true;
}""",
        """bool calibrateMq2CleanAir(float knownCleanAirRatio) {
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

  float pct = (r.voltagePin / MQ135_ADC_VREF) * 100.0f;
  r.lightPct = constrain(pct, 0.0f, 100.0f);

  float rRatio = constrain(10.0f / max(0.05f, r.resistanceKohm), 0.01f, 100.0f);
  r.luxEstimate = constrain(120.0f * pow(rRatio, 1.35f), 0.0f, 10000.0f);
  r.healthState = SENSOR_OK;
  return r;
}""",
        "Sensors.cpp (readLdrDetailed)"
    )

    patch_idempotent(
        cpp_path,
        "LdrReading ldr = readLdrDetailed();",
        """  Mq135Reading mq = readMq135Detailed(t, h);
  Mq135Reading mq2 = readMq2Detailed(t, h);

  if (mq2.warmedUp && mq2.healthState == SENSOR_OK) {
    if (!mq2BaselineInitialized) {
      mq2BaselineRatio = mq2.rsR0Ratio;
      mq2BaselineInitialized = true;
    } else if (currentData.risk_level == RISK_NORMAL) {
      mq2BaselineRatio = (0.05f * mq2.rsR0Ratio) + (0.95f * mq2BaselineRatio);
    }
  }

  if (mq.warmedUp && mq.healthState == SENSOR_OK) {
    if (!mqBaselineInitialized) {
      mqBaselineRatio     = mq.rsR0Ratio;
      mqBaselineInitialized = true;
    } else {
      if (currentData.risk_level == RISK_NORMAL) {
        mqBaselineRatio = (0.05f * mq.rsR0Ratio) + (0.95f * mqBaselineRatio);
      }
    }
  }""",
        """  Mq135Reading mq = readMq135Detailed(t, h);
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
  }""",
        "Sensors.cpp (amostragem LDR)"
    )

    patch_idempotent(
        cpp_path,
        "s.ldr_lux_est      = ldr.luxEstimate;",
        """  s.mq2_state        = mq2.healthState;
  s.servo_angle      = getServoAngle();
  s.cpu_temp         = sysH.cpuTemperature;""",
        """  s.mq2_state        = mq2.healthState;
  s.servo_angle      = getServoAngle();
  s.ldr_raw          = ldr.rawAdc;
  s.ldr_voltage      = ldr.voltagePin;
  s.ldr_pct          = ldr.lightPct;
  s.ldr_lux_est      = ldr.luxEstimate;
  s.ldr_state        = ldr.healthState;
  s.cpu_temp         = sysH.cpuTemperature;""",
        "Sensors.cpp (SensorData LDR)"
    )

    patch_idempotent(
        cpp_path,
        '\\"ldr_pct\\":%.1f',
        '''  Serial.printf("USB_JSON:{\\"sample_seq\\":%lu,\\"uptime_sec\\":%lu,\\"temperature\\":%.2f,\\"humidity\\":%.2f,\\"mq_raw\\":%ld,\\"mq_voltage\\":%.3f,\\"mq_rs_kohm\\":%.2f,\\"mq_ratio\\":%.3f,\\"mq_ppm_est\\":%.1f,\\"mq2_raw\\":%ld,\\"mq2_voltage\\":%.3f,\\"mq2_rs_kohm\\":%.2f,\\"mq2_ratio\\":%.3f,\\"mq2_ppm_est\\":%.1f,\\"tilt_logic\\":%d,\\"tilt_active\\":%d,\\"tilt_events\\":%lu,\\"tilt_armed\\":%d,\\"tilt_sound\\":%d,\\"collection_beep\\":%d,\\"night_mute\\":%d,\\"buzzer_muted\\":%d,\\"servo_angle\\":%u,\\"cpu_temp\\":%.1f,\\"free_heap\\":%lu,\\"wifi_rssi\\":%d,\\"risk_name\\":\\"%s\\",\\"classifier\\":\\"%s\\"}\\n",''',
        '''  Serial.printf("USB_JSON:{\\"sample_seq\\":%lu,\\"uptime_sec\\":%lu,\\"temperature\\":%.2f,\\"humidity\\":%.2f,\\"mq_raw\\":%ld,\\"mq_voltage\\":%.3f,\\"mq_rs_kohm\\":%.2f,\\"mq_ratio\\":%.3f,\\"mq_ppm_est\\":%.1f,\\"mq2_raw\\":%ld,\\"mq2_voltage\\":%.3f,\\"mq2_rs_kohm\\":%.2f,\\"mq2_ratio\\":%.3f,\\"mq2_ppm_est\\":%.1f,\\"ldr_raw\\":%ld,\\"ldr_voltage\\":%.3f,\\"ldr_pct\\":%.1f,\\"ldr_lux_est\\":%.1f,\\"tilt_logic\\":%d,\\"tilt_active\\":%d,\\"tilt_events\\":%lu,\\"tilt_armed\\":%d,\\"tilt_sound\\":%d,\\"collection_beep\\":%d,\\"night_mute\\":%d,\\"buzzer_muted\\":%d,\\"servo_angle\\":%u,\\"cpu_temp\\":%.1f,\\"free_heap\\":%lu,\\"wifi_rssi\\":%d,\\"risk_name\\":\\"%s\\",\\"classifier\\":\\"%s\\"}\\n",''',
        "Sensors.cpp (USB_JSON header)"
    )

    patch_idempotent(
        cpp_path,
        "currentData.ldr_lux_est,",
        """                currentData.mq2_ratio,
                currentData.mq2_ppm_est,
                (int)lastStableTiltLogic,""",
        """                currentData.mq2_ratio,
                currentData.mq2_ppm_est,
                (long)currentData.ldr_raw,
                currentData.ldr_voltage,
                currentData.ldr_pct,
                currentData.ldr_lux_est,
                (int)lastStableTiltLogic,""",
        "Sensors.cpp (USB_JSON args)"
    )


def update_model_analytics_exporter():
    m_path = os.path.join(FW_DIR, "AtalaiaModel.h")
    cm = read_utf8(m_path)
    if "MQ-2 no D35" in cm or "MQ-2 (D35)" in cm:
        cm = cm.replace("MQ-2 no D35", "MQ-2 no D32").replace("MQ-2 (D35)", "MQ-2 (D32)")
        write_utf8(m_path, cm)
    else:
        print("[SKIP/OK] AtalaiaModel.h ja atualizado.")

    dah = os.path.join(FW_DIR, "DataAnalytics.h")
    patch_idempotent(
        dah,
        "VAR_LDR_PCT",
        "  VAR_MQ2_RATIO   = 9,\n  VAR_MQ2_EST     = 10\n};",
        "  VAR_MQ2_RATIO   = 9,\n  VAR_MQ2_EST     = 10,\n  VAR_LDR_PCT     = 11,\n  VAR_LDR_RAW     = 12\n};",
        "DataAnalytics.h"
    )

    dac = os.path.join(FW_DIR, "DataAnalytics.cpp")
    patch_idempotent(
        dac,
        "case VAR_LDR_PCT:",
        "    case VAR_MQ2_EST:     return s.mq2_ppm_est;\n    default:              return s.temperature;",
        "    case VAR_MQ2_EST:     return s.mq2_ppm_est;\n    case VAR_LDR_PCT:     return s.ldr_pct;\n    case VAR_LDR_RAW:     return (float)s.ldr_raw;\n    default:              return s.temperature;",
        "DataAnalytics.cpp (extractVariableValue)"
    )
    patch_idempotent(
        dac,
        "if (var == VAR_LDR_PCT || var == VAR_LDR_RAW)",
        "  if (var == VAR_MQ2_RAW || var == VAR_MQ2_RATIO || var == VAR_MQ2_EST) {\n    return (s.mq2_state != SENSOR_FAIL && s.mq2_raw >= 0 && s.mq2_raw <= 4095);\n  }",
        "  if (var == VAR_MQ2_RAW || var == VAR_MQ2_RATIO || var == VAR_MQ2_EST) {\n    return (s.mq2_state != SENSOR_FAIL && s.mq2_raw >= 0 && s.mq2_raw <= 4095);\n  }\n  if (var == VAR_LDR_PCT || var == VAR_LDR_RAW) {\n    return (s.ldr_raw >= 0 && s.ldr_raw <= 4095);\n  }",
        "DataAnalytics.cpp (isSampleValidForVar)"
    )

    dec = os.path.join(FW_DIR, "DataExporter.cpp")
    patch_idempotent(
        dec,
        '\\"ldr_pct\\"',
        '      row += "\\"mq_est\\":" + String(s.mq135_ppm_est, 1) + ",";',
        '      row += "\\"mq_est\\":" + String(s.mq135_ppm_est, 1) + ",";\n      row += "\\"mq2_ratio\\":" + String(s.mq2_ratio, 3) + ",";\n      row += "\\"mq2_est\\":" + String(s.mq2_ppm_est, 1) + ",";\n      row += "\\"ldr_raw\\":" + String(s.ldr_raw) + ",";\n      row += "\\"ldr_pct\\":" + String(s.ldr_pct, 1) + ",";',
        "DataExporter.cpp"
    )


def update_storage_saas_web():
    st_path = os.path.join(FW_DIR, "Storage.cpp")
    patch_idempotent(
        st_path,
        "sysCfg.servoTrimUs         = 0;",
        "  sysCfg.servoDefaultAngle   = 90;\n  sysCfg.servoAutoAlertSweep = false;",
        "  sysCfg.servoDefaultAngle   = 90;\n  sysCfg.servoAutoAlertSweep = false;\n  sysCfg.servoTrimUs         = 0;",
        "Storage.cpp (defaults)"
    )
    patch_idempotent(
        st_path,
        'sysCfg.servoTrimUs         = doc["srv_trim"] | 0;',
        '    sysCfg.servoDefaultAngle   = doc["srv_ang"] | 90;\n    sysCfg.servoAutoAlertSweep = doc["srv_auto"] | false;',
        '    sysCfg.servoDefaultAngle   = doc["srv_ang"] | 90;\n    sysCfg.servoAutoAlertSweep = doc["srv_auto"] | false;\n    sysCfg.servoTrimUs         = doc["srv_trim"] | 0;',
        "Storage.cpp (load)"
    )
    patch_idempotent(
        st_path,
        'doc["srv_trim"]     = sysCfg.servoTrimUs;',
        '  doc["srv_ang"]      = sysCfg.servoDefaultAngle;\n  doc["srv_auto"]     = sysCfg.servoAutoAlertSweep;',
        '  doc["srv_ang"]      = sysCfg.servoDefaultAngle;\n  doc["srv_auto"]     = sysCfg.servoAutoAlertSweep;\n  doc["srv_trim"]     = sysCfg.servoTrimUs;',
        "Storage.cpp (save)"
    )

    sc_path = os.path.join(FW_DIR, "SaaSClient.cpp")
    patch_idempotent(
        sc_path,
        'cmd["trim_us"].is<int>()',
        """      } else if (cmd["angle"].is<int>()) {
        uint8_t ang = (uint8_t)constrain(cmd["angle"].as<int>(), 0, 180);
        sysCfg.servoDefaultAngle = ang;
        setServoAngle(ang, true);
        saveSystemConfig();
      }""",
        """      } else if (cmd["trim_us"].is<int>()) {
        setServoTrimUs((int16_t)cmd["trim_us"].as<int>());
        saveSystemConfig();
      } else if (cmd["angle"].is<int>()) {
        uint8_t ang = (uint8_t)constrain(cmd["angle"].as<int>(), 0, 180);
        sysCfg.servoDefaultAngle = ang;
        setServoAngle(ang, true);
        saveSystemConfig();
      }""",
        "SaaSClient.cpp (trim_us)"
    )
    patch_idempotent(
        sc_path,
        'doc["ldr_pct"]',
        """  doc["servo_angle"]    = getServoAngle();
  doc["servo_auto"]     = sysCfg.servoAutoAlertSweep;""",
        """  doc["servo_angle"]    = getServoAngle();
  doc["servo_pulse_us"] = getServoLastPulseUs();
  doc["servo_trim_us"]  = sysCfg.servoTrimUs;
  doc["servo_auto"]     = sysCfg.servoAutoAlertSweep;
  doc["ldr_raw"]        = currentData.ldr_raw;
  doc["ldr_voltage"]    = currentData.ldr_voltage;
  doc["ldr_pct"]        = currentData.ldr_pct;
  doc["ldr_lux_est"]    = currentData.ldr_lux_est;""",
        "SaaSClient.cpp (LDR telemetry)"
    )

    wi_path = os.path.join(FW_DIR, "WebInterface.cpp")
    patch_idempotent(
        wi_path,
        'doc["ldr_pct"]',
        """  doc["servo_angle"]    = getServoAngle();
  doc["servo_auto"]     = sysCfg.servoAutoAlertSweep;""",
        """  doc["servo_angle"]    = getServoAngle();
  doc["servo_pulse_us"] = getServoLastPulseUs();
  doc["servo_trim_us"]  = sysCfg.servoTrimUs;
  doc["servo_auto"]     = sysCfg.servoAutoAlertSweep;
  doc["ldr_raw"]        = currentData.ldr_raw;
  doc["ldr_voltage"]    = currentData.ldr_voltage;
  doc["ldr_pct"]        = currentData.ldr_pct;
  doc["ldr_lux_est"]    = currentData.ldr_lux_est;""",
        "WebInterface.cpp (telemetry LDR)"
    )
    patch_idempotent(
        wi_path,
        "constrain(varIdx, 0, 12)",
        "  int varIdx = server.hasArg(\"var\") ? server.arg(\"var\").toInt() : 0;\n  AnalyticsVariable var = (AnalyticsVariable)constrain(varIdx, 0, 10);",
        "  int varIdx = server.hasArg(\"var\") ? server.arg(\"var\").toInt() : 0;\n  AnalyticsVariable var = (AnalyticsVariable)constrain(varIdx, 0, 12);",
        "WebInterface.cpp (analytics max)"
    )
    patch_idempotent(
        wi_path,
        'o["ldr"]',
        '      o["srv"]  = buf[i].servo_angle;',
        '      o["srv"]  = buf[i].servo_angle;\n      o["ldr"]  = buf[i].ldr_pct;\n      o["ldr_v"]= buf[i].ldr_voltage;',
        "WebInterface.cpp (series LDR)"
    )
    patch_idempotent(
        wi_path,
        'server.hasArg("trim_us")',
        """    uint8_t ang = (uint8_t)constrain(server.arg("angle").toInt(), 0, 180);""",
        """    if (server.hasArg("trim_us")) {
      setServoTrimUs((int16_t)server.arg("trim_us").toInt());
      saveSystemConfig();
      sendJson(200, "{\\"ok\\":true,\\"message\\":\\"Trim Servo SG90 (D13) atualizado\\"}");
      return;
    }
    uint8_t ang = (uint8_t)constrain(server.arg("angle").toInt(), 0, 180);""",
        "WebInterface.cpp (servo trim)"
    )


def update_sql_and_backend():
    # 1. sql/schema.sql completo e idempotente para Neon Postgres
    schema_path = os.path.join(SQL_DIR, "schema.sql")
    schema_sql = """-- ============================================================================
-- ATALAIA 3 v6.2 SAAS — SCHEMA NEON SERVERLESS POSTGRES (atalaia_db)
-- ============================================================================

CREATE TABLE IF NOT EXISTS telemetry_samples (
  id BIGSERIAL PRIMARY KEY,
  station_id VARCHAR(32) NOT NULL DEFAULT 'ATALAIA-03',
  firmware VARCHAR(24) DEFAULT '6.2.0-SAAS',
  session_id BIGINT DEFAULT 0,
  sample_seq BIGINT DEFAULT 0,
  device_unix_ts BIGINT DEFAULT 0,
  uptime_sec BIGINT DEFAULT 0,
  temperature DOUBLE PRECISION,
  humidity DOUBLE PRECISION,
  heat_index DOUBLE PRECISION,
  dew_point DOUBLE PRECISION,
  temp_rate_min DOUBLE PRECISION,
  mq_raw INTEGER,
  mq_voltage DOUBLE PRECISION,
  mq_rs_kohm DOUBLE PRECISION,
  mq_ratio DOUBLE PRECISION,
  mq_ppm_est DOUBLE PRECISION,
  mq_cal BOOLEAN DEFAULT FALSE,
  mq2_raw INTEGER DEFAULT 0,
  mq2_voltage DOUBLE PRECISION DEFAULT 0,
  mq2_rs_kohm DOUBLE PRECISION DEFAULT 0,
  mq2_ratio DOUBLE PRECISION DEFAULT 1.0,
  mq2_ppm_est DOUBLE PRECISION DEFAULT 0,
  servo_angle INTEGER DEFAULT 90,
  ldr_raw INTEGER DEFAULT 0,
  ldr_voltage DOUBLE PRECISION DEFAULT 0,
  ldr_pct DOUBLE PRECISION DEFAULT 0,
  ldr_lux_est DOUBLE PRECISION DEFAULT 0,
  tilt_active BOOLEAN DEFAULT FALSE,
  tilt_logic BOOLEAN DEFAULT FALSE,
  tilt_events INTEGER DEFAULT 0,
  tilt_armed BOOLEAN DEFAULT TRUE,
  tilt_pattern INTEGER DEFAULT 0,
  buzzer_muted BOOLEAN DEFAULT FALSE,
  risk_level INTEGER DEFAULT 0,
  risk_name VARCHAR(24) DEFAULT 'NORMAL',
  classifier VARCHAR(48) DEFAULT 'AMBIENTE_ESTAVEL',
  dht_model VARCHAR(16) DEFAULT 'DHT22',
  cpu_temp DOUBLE PRECISION,
  free_heap BIGINT,
  wifi_rssi INTEGER,
  local_ip VARCHAR(32),
  storage_used INTEGER DEFAULT 0,
  storage_cap INTEGER DEFAULT 4320,
  location_place VARCHAR(96),
  location_city VARCHAR(64),
  lat DOUBLE PRECISION,
  lon DOUBLE PRECISION,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Migracoes idempotentes para bancos ja provisionados
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_raw INTEGER DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_voltage DOUBLE PRECISION DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_rs_kohm DOUBLE PRECISION DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ratio DOUBLE PRECISION DEFAULT 1.0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ppm_est DOUBLE PRECISION DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_angle INTEGER DEFAULT 90;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_raw INTEGER DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_voltage DOUBLE PRECISION DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_pct DOUBLE PRECISION DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_lux_est DOUBLE PRECISION DEFAULT 0;

CREATE INDEX IF NOT EXISTS idx_telemetry_station_created ON telemetry_samples (station_id, created_at DESC);

CREATE TABLE IF NOT EXISTS device_events (
  id BIGSERIAL PRIMARY KEY,
  station_id VARCHAR(32) NOT NULL DEFAULT 'ATALAIA-03',
  device_event_id BIGINT DEFAULT 0,
  uptime_sec BIGINT DEFAULT 0,
  category VARCHAR(24),
  severity VARCHAR(24),
  source VARCHAR(24),
  description TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_events_station_created ON device_events (station_id, created_at DESC);

CREATE TABLE IF NOT EXISTS device_commands (
  id BIGSERIAL PRIMARY KEY,
  station_id VARCHAR(32) NOT NULL DEFAULT 'ATALAIA-03',
  payload JSONB NOT NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  executed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_commands_pending ON device_commands (station_id, status, created_at ASC);
"""
    write_utf8(schema_path, schema_sql)

    # 2. saas_vercel/lib/db.js (garante colunas LDR via DDL auto-migravel)
    db_path = os.path.join(SAAS_DIR, "lib", "db.js")
    cdb = read_utf8(db_path)
    if "ldr_pct" not in cdb:
        if "ADD COLUMN IF NOT EXISTS servo_angle INTEGER DEFAULT 90;" in cdb:
            cdb = cdb.replace(
                "ADD COLUMN IF NOT EXISTS servo_angle INTEGER DEFAULT 90;",
                """ADD COLUMN IF NOT EXISTS servo_angle INTEGER DEFAULT 90;
    ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_raw INTEGER DEFAULT 0;
    ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_voltage DOUBLE PRECISION DEFAULT 0;
    ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_pct DOUBLE PRECISION DEFAULT 0;
    ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_lux_est DOUBLE PRECISION DEFAULT 0;""",
                1
            )
            write_utf8(db_path, cdb)
        else:
            print("[AVISO] Verifique manualmente saas_vercel/lib/db.js (bloco ALTER TABLE distinto).")
    else:
        print("[SKIP/OK] saas_vercel/lib/db.js ja possui colunas LDR.")

    # 3. saas_vercel/api/ingest.js
    ing_path = os.path.join(SAAS_DIR, "api", "ingest.js")
    cing = read_utf8(ing_path)
    if "ldr_pct" not in cing:
        cing = cing.replace(
            "const servoAngle = Number.isFinite(Number(body.servo_angle)) ? Math.round(Number(body.servo_angle)) : 90;",
            """const servoAngle = Number.isFinite(Number(body.servo_angle)) ? Math.round(Number(body.servo_angle)) : 90;
    const ldrRaw = Number.isFinite(Number(body.ldr_raw)) ? Math.round(Number(body.ldr_raw)) : 0;
    const ldrVoltage = Number.isFinite(Number(body.ldr_voltage)) ? Number(body.ldr_voltage) : 0;
    const ldrPct = Number.isFinite(Number(body.ldr_pct)) ? Number(body.ldr_pct) : 0;
    const ldrLuxEst = Number.isFinite(Number(body.ldr_lux_est)) ? Number(body.ldr_lux_est) : 0;""",
            1
        )
        cing = cing.replace(
            "mq2_raw, mq2_voltage, mq2_rs_kohm, mq2_ratio, mq2_ppm_est, servo_angle,",
            "mq2_raw, mq2_voltage, mq2_rs_kohm, mq2_ratio, mq2_ppm_est, servo_angle, ldr_raw, ldr_voltage, ldr_pct, ldr_lux_est,",
            1
        )
        cing = cing.replace(
            "${mq2Raw}, ${mq2Voltage}, ${mq2Rs}, ${mq2Ratio}, ${mq2Ppm}, ${servoAngle},",
            "${mq2Raw}, ${mq2Voltage}, ${mq2Rs}, ${mq2Ratio}, ${mq2Ppm}, ${servoAngle}, ${ldrRaw}, ${ldrVoltage}, ${ldrPct}, ${ldrLuxEst},",
            1
        )
        write_utf8(ing_path, cing)
    else:
        print("[SKIP/OK] saas_vercel/api/ingest.js ja atualizado.")

    # 4. saas_vercel/api/telemetry.js
    tel_path = os.path.join(SAAS_DIR, "api", "telemetry.js")
    ctel = read_utf8(tel_path)
    if "ldr_pct" not in ctel:
        ctel = ctel.replace(
            "mq2_raw, mq2_voltage, mq2_rs_kohm, mq2_ratio, mq2_ppm_est, servo_angle,",
            "mq2_raw, mq2_voltage, mq2_rs_kohm, mq2_ratio, mq2_ppm_est, servo_angle, ldr_raw, ldr_voltage, ldr_pct, ldr_lux_est,",
            1
        )
        write_utf8(tel_path, ctel)
    else:
        print("[SKIP/OK] saas_vercel/api/telemetry.js ja atualizado.")


def main():
    print("=================================================================")
    print("  ATALAIA 3 v6.2 — AJUSTE 8 (IDEMPOTENTE: FIRMWARE + NEON + API)")
    print("=================================================================")
    update_config_h()
    update_actuators()
    update_sensors()
    update_model_analytics_exporter()
    update_storage_saas_web()
    update_sql_and_backend()
    print("\n[CONCLUIDO] Todos os modulos de Firmware, SQL Neon e APIs Vercel verificados e atualizados!")


if __name__ == "__main__":
    main()