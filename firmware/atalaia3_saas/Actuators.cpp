#include "Actuators.h"
#include "EventManager.h"
#include <time.h>

// ============================================================================
// ESTADO INTERNO DOS ATUADORES (MÁQUINA DE ESTADOS 100% NÃO-BLOQUEANTE)
// ============================================================================
static SoundRiskMode activeSoundMode   = SR_IDLE;
static SoundRiskMode manualTestMode    = SR_IDLE;
static unsigned long manualTestEndMs   = 0;
static unsigned long soundNextStepMs   = 0;
static uint16_t      soundStepCounter  = 0;
static unsigned long countdownStartMs  = 0;
static bool          buzzerOutputState = false;

// Silenciamento temporário
static unsigned long tempMuteEndMs     = 0;

// Feedback curto não-bloqueante de coleta
static unsigned long shortBeepEndMs    = 0;

// Estado do Servo Motor SG90 (D13 - LEDC Ch 4 exclusivo, 14 bits @ 50 Hz)
static uint8_t       currentServoAngle  = 90;
static uint32_t      currentServoPulseUs = 1475;
static bool          servoSweepActive   = false;
static unsigned long servoSweepEndMs    = 0;
static unsigned long lastServoStepMs    = 0;
static int           servoSweepDir      = 15;

// Estado físico atual dos 3 LEDs (para telemetria actuators_mask)
static uint8_t currentGreenPwm = 0;
static uint8_t currentBluePwm  = 0;
static uint8_t currentRedPwm   = 0;

// Temporizadores dos LEDs
static int           greenBreathVal    = 10;
static int           greenBreathDir    = 4;
static unsigned long lastGreenStepMs   = 0;
static bool          greenBlinkState   = false;
static unsigned long greenPulseEndMs   = 0;

static unsigned long blueActivityEndMs = 0;
static unsigned long lastBlueBlinkMs   = 0;
static bool          blueBlinkState    = false;

static unsigned long lastRedStepMs     = 0;
static bool          redBlinkState     = false;

// Flags de alarmes ativos independentes
static bool alarmTiltActive   = false;
static TiltAlarmPattern activeTiltPattern = TILT_PAT_AMBULANCE;
static bool alarmGasActive    = false;
static bool alarmThermActive  = false;
static bool alarmSensorActive = false;

static void writePwmPin(uint8_t pin, uint8_t channel, uint8_t duty) {
#if ESP_ARDUINO_VERSION >= ESP_ARDUINO_VERSION_VAL(3, 0, 0)
  ledcWrite(pin, duty);
#else
  ledcWrite(channel, duty);
#endif
}

static void setLedGreenRaw(uint8_t duty) {
  currentGreenPwm = duty;
  writePwmPin(PIN_LED_VERDE, LEDC_CH_LED_VERDE, duty);
}

static void setLedBlueRaw(uint8_t duty) {
  currentBluePwm = duty;
  writePwmPin(PIN_LED_AZUL, LEDC_CH_LED_AZUL, duty);
}

static void setLedRedRaw(uint8_t duty) {
  currentRedPwm = duty;
  writePwmPin(PIN_LED_VERMELHO, LEDC_CH_LED_VERMELHO, duty);
}

static void setBuzzerRaw(bool on) {
  if (!sysCfg.masterSoundEnabled || isTemporaryMuteActive()) {
    on = false;
  }
  buzzerOutputState = on;
  digitalWrite(PIN_BUZZER_5V, on ? HIGH : LOW);
}

static void writeServoPulseUs(uint32_t pulseUs) {
  int32_t adjusted = (int32_t)pulseUs + (int32_t)sysCfg.servoTrimUs;
  uint32_t clampedUs = (uint32_t)constrain(adjusted, (int32_t)500, (int32_t)2500);
  currentServoPulseUs = clampedUs;
  // 14-bit resolution (max 16383) @ 50 Hz (periodo 20000 us) -> totalmente suportado pelo hardware ESP32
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
}

void triggerServoSweepTest(uint32_t durationMs) {
  servoSweepActive = true;
  servoSweepEndMs  = millis() + constrain(durationMs, 1000UL, 10000UL);
  lastServoStepMs  = 0;
  logSystemEvent(EVT_SYSTEM, 0, "Teste de varredura do Servo SG90 (D13) iniciado.", "SERVO");
}

void setServoAutoAlertEnabled(bool enabled) {
  sysCfg.servoAutoAlertSweep = enabled;
  logSystemEvent(EVT_SYSTEM, 0, enabled ? "Atuacao automatica do Servo SG90 ATIVADA." : "Atuacao automatica do Servo SG90 DESATIVADA.", "SERVO");
}

void actuatorsInit() {
#if ESP_ARDUINO_VERSION >= ESP_ARDUINO_VERSION_VAL(3, 0, 0)
  ledcAttachChannel(PIN_LED_VERDE,    PWM_FREQ_LED, PWM_RES_BITS, LEDC_CH_LED_VERDE);
  ledcAttachChannel(PIN_LED_AZUL,     PWM_FREQ_LED, PWM_RES_BITS, LEDC_CH_LED_AZUL);
  ledcAttachChannel(PIN_LED_VERMELHO, PWM_FREQ_LED, PWM_RES_BITS, LEDC_CH_LED_VERMELHO);
  ledcAttachChannel(PIN_SERVO_SG90,   PWM_FREQ_SERVO, PWM_RES_SERVO_BITS, LEDC_CH_SERVO_SG90);
#else
  ledcSetup(LEDC_CH_LED_VERDE, PWM_FREQ_LED, PWM_RES_BITS);
  ledcAttachPin(PIN_LED_VERDE, LEDC_CH_LED_VERDE);

  ledcSetup(LEDC_CH_LED_AZUL, PWM_FREQ_LED, PWM_RES_BITS);
  ledcAttachPin(PIN_LED_AZUL, LEDC_CH_LED_AZUL);

  ledcSetup(LEDC_CH_LED_VERMELHO, PWM_FREQ_LED, PWM_RES_BITS);
  ledcAttachPin(PIN_LED_VERMELHO, LEDC_CH_LED_VERMELHO);

  ledcSetup(LEDC_CH_SERVO_SG90, PWM_FREQ_SERVO, PWM_RES_SERVO_BITS);
  ledcAttachPin(PIN_SERVO_SG90, LEDC_CH_SERVO_SG90);
#endif

  pinMode(PIN_BUZZER_5V, OUTPUT);
  digitalWrite(PIN_BUZZER_5V, LOW);

  setLedGreenRaw(0);
  setLedBlueRaw(0);
  setLedRedRaw(0);
  setServoAngle(90, false);

  // Confirmacao sonora dupla de boot no D14
  digitalWrite(PIN_BUZZER_5V, HIGH);
  delay(85);
  digitalWrite(PIN_BUZZER_5V, LOW);
  delay(75);
  digitalWrite(PIN_BUZZER_5V, HIGH);
  delay(85);
  digitalWrite(PIN_BUZZER_5V, LOW);
}

uint8_t getActuatorsStateMask() {
  uint8_t mask = 0;
  if (currentGreenPwm > 0) mask |= (1 << 0);
  if (currentBluePwm  > 0) mask |= (1 << 1);
  if (currentRedPwm   > 0) mask |= (1 << 2);
  if (buzzerOutputState)   mask |= (1 << 3);
  if (servoSweepActive)    mask |= (1 << 4);
  return mask;
}

// ============================================================================
// CONFIGURAÇÃO INDIVIDUAL DOS LEDS
// ============================================================================
void setLedGreenMode(LedGreenMode mode, uint8_t pwmMax, uint16_t blinkMs) {
  sysCfg.ledGreenMode    = (uint8_t)mode;
  sysCfg.ledGreenPwm     = pwmMax;
  sysCfg.ledGreenBlinkMs = constrain(blinkMs, (uint16_t)100, (uint16_t)5000);
  logSystemEvent(EVT_LED, 0,
                 "LED Verde (D25) modo=" + String((int)mode) + " PWM=" + String(pwmMax),
                 "ACTUATORS");
}

void setLedBlueMode(LedBlueMode mode, uint8_t pwmMax) {
  sysCfg.ledBlueMode = (uint8_t)mode;
  sysCfg.ledBluePwm  = pwmMax;
  logSystemEvent(EVT_LED, 0,
                 "LED Azul (D26) modo=" + String((int)mode) + " PWM=" + String(pwmMax),
                 "ACTUATORS");
}

void setLedRedMode(LedRedMode mode, uint8_t pwmMax) {
  sysCfg.ledRedMode = (uint8_t)mode;
  sysCfg.ledRedPwm  = pwmMax;
  logSystemEvent(EVT_LED, 0,
                 "LED Vermelho (D27) modo=" + String((int)mode) + " PWM=" + String(pwmMax),
                 "ACTUATORS");
}

void triggerBlueCommBlink(uint16_t durationMs) {
  unsigned long target = millis() + durationMs;
  if (target > blueActivityEndMs) blueActivityEndMs = target;
}

void triggerBlueSamplePulse(uint16_t durationMs) {
  unsigned long target = millis() + durationMs;
  if (target > blueActivityEndMs) blueActivityEndMs = target;
  greenPulseEndMs = millis() + 90UL;
}

void triggerBlueExportPulse(uint16_t durationMs) {
  unsigned long target = millis() + durationMs;
  if (target > blueActivityEndMs) blueActivityEndMs = target;
}

void triggerBlueTelegramBlink(uint16_t durationMs) {
  unsigned long target = millis() + durationMs;
  if (target > blueActivityEndMs) blueActivityEndMs = target;
}

void triggerCollectionBeepNonBlocking() {
  if (!sysCfg.masterSoundEnabled || !sysCfg.collectionBeepEnabled) return;
  if (tempMuteEndMs > 0 && millis() >= tempMuteEndMs) {
    tempMuteEndMs = 0;
  }
  if (isTemporaryMuteActive()) return;
  if (activeSoundMode != SR_IDLE || manualTestMode != SR_IDLE) return;
  // Silencio noturno opcional controlado pelo usuario (22:00 as 06:59)
  if (sysCfg.nightMuteEnabled && ntpSynced) {
    struct tm tmNow;
    if (getLocalTime(&tmNow, 5)) {
      if (tmNow.tm_hour >= 22 || tmNow.tm_hour < 7) return;
    }
  }
  uint32_t pulse = constrain((uint32_t)sysCfg.beepPulseMs, 95UL, 180UL);
  shortBeepEndMs = millis() + pulse;
  setBuzzerRaw(true);
}

// ============================================================================
// ALARMES INDEPENDENTES (SW-520D, GÁS, TÉRMICO, FALHA SENSOR)
// ============================================================================
void startTiltAlarm(TiltAlarmPattern pattern) {
  if (!sysCfg.tiltAlarmArmed) {
    alarmTiltActive = false;
    return;
  }
  activeTiltPattern = pattern;
  alarmTiltActive   = true;
  countdownStartMs  = millis();
  soundStepCounter  = 0;
  soundNextStepMs   = millis();
}

void stopTiltAlarm() {
  alarmTiltActive = false;
  if (activeSoundMode == SR_TILT_AMBULANCE || activeSoundMode == SR_TILT_COUNTDOWN) {
    activeSoundMode = SR_IDLE;
    setBuzzerRaw(false);
  }
}

void startGasAlarm() {
  if (!alarmGasActive) {
    alarmGasActive   = true;
    soundStepCounter = 0;
    soundNextStepMs  = millis();
  }
}

void stopGasAlarm() {
  alarmGasActive = false;
}

void startThermalAlarm() {
  if (!alarmThermActive) {
    alarmThermActive = true;
    soundStepCounter = 0;
    soundNextStepMs  = millis();
  }
}

void stopThermalAlarm() {
  alarmThermActive = false;
}

void startSensorFailAlarm() {
  if (!alarmSensorActive) {
    alarmSensorActive = true;
    soundStepCounter  = 0;
    soundNextStepMs   = millis();
  }
}

void stopSensorFailAlarm() {
  alarmSensorActive = false;
}

// ============================================================================
// TESTES MANUAIS DE ÁUDIO (ISOLADOS DOS ALARMES REAIS)
// ============================================================================
void triggerAudioTest(SoundRiskMode testMode, uint32_t durationMs) {
  tempMuteEndMs = 0;
  sysCfg.masterSoundEnabled = true;
  manualTestMode   = testMode;
  manualTestEndMs  = millis() + constrain(durationMs, 250UL, 10000UL);
  countdownStartMs = millis();
  soundStepCounter = 0;
  soundNextStepMs  = millis();
  logSystemEvent(EVT_AUDIO, 0,
                 "Teste manual de audio iniciado (modo " + String((int)testMode) + ").",
                 "AUDIO");
}

void stopManualAudioTest() {
  manualTestMode = SR_IDLE;
  if (activeSoundMode == SR_IDLE) {
    setBuzzerRaw(false);
  }
}

// ============================================================================
// CONTROLES DE SILENCIAMENTO GRANULAR
// ============================================================================
void setMasterSound(bool enabled) {
  sysCfg.masterSoundEnabled = enabled;
  if (!enabled) setBuzzerRaw(false);
  logSystemEvent(EVT_AUDIO, 0, enabled ? "Som geral ATIVADO." : "Som geral DESATIVADO.", "AUDIO");
}

void setAlarmsAudioEnabled(bool enabled) {
  sysCfg.alarmsAudioEnabled = enabled;
  if (!enabled) setBuzzerRaw(false);
  logSystemEvent(EVT_AUDIO, 0,
                 enabled ? "Audio de alarmes ATIVADO." : "Audio de alarmes SILENCIADO (LEDs e eventos ativos).",
                 "AUDIO");
}

void setTiltSoundEnabled(bool enabled) {
  sysCfg.tiltSoundEnabled = enabled;
  if (!enabled && (activeSoundMode == SR_TILT_AMBULANCE || activeSoundMode == SR_TILT_COUNTDOWN)) {
    setBuzzerRaw(false);
  }
  logSystemEvent(EVT_AUDIO, 0,
                 enabled ? "Som exclusivo do SW-520D ATIVADO." : "Som exclusivo do SW-520D DESATIVADO (demais sons ativos).",
                 "AUDIO");
}

void setNightMuteEnabled(bool enabled) {
  sysCfg.nightMuteEnabled = enabled;
  logSystemEvent(EVT_AUDIO, 0,
                 enabled ? "Bloqueio sonoro noturno (22h-07h) ATIVADO." : "Bloqueio sonoro noturno DESATIVADO.",
                 "AUDIO");
}

void setCollectionBeepEnabled(bool enabled) {
  sysCfg.collectionBeepEnabled = enabled;
  if (enabled) {
    tempMuteEndMs = 0;
    sysCfg.masterSoundEnabled = true;
  }
  logSystemEvent(EVT_AUDIO, 0,
                 enabled ? "Feedback sonoro de coleta ATIVADO." : "Feedback sonoro de coleta DESATIVADO.",
                 "AUDIO");
}

void setTemporaryMute(uint32_t durationSec) {
  tempMuteEndMs = millis() + (constrain(durationSec, 10UL, 3600UL) * 1000UL);
  setBuzzerRaw(false);
  logSystemEvent(EVT_AUDIO, 1,
                 "Silenciamento temporario ativado por " + String(durationSec) + "s.",
                 "AUDIO");
}

void clearTemporaryMute() {
  tempMuteEndMs = 0;
}

bool isTemporaryMuteActive() {
  return (tempMuteEndMs > 0 && millis() < tempMuteEndMs);
}

uint32_t getTemporaryMuteRemainingSec() {
  if (!isTemporaryMuteActive()) return 0;
  return (uint32_t)((tempMuteEndMs - millis()) / 1000UL);
}

bool isBuzzerSilenced() {
  return (!sysCfg.masterSoundEnabled || !sysCfg.alarmsAudioEnabled || isTemporaryMuteActive());
}

void silenceAllBuzzerNow() {
  manualTestMode = SR_IDLE;
  shortBeepEndMs = 0;
  setTemporaryMute(300UL);
  setBuzzerRaw(false);
  logSystemEvent(EVT_AUDIO, 1,
                 "Buzzer silenciado imediatamente por 300s (deteccao e demais alarmes permanecem ativos).",
                 "AUDIO");
}

// ============================================================================
// ATUALIZAÇÃO PERIÓDICA DOS 3 LEDS E DA MÁQUINA DE ESTADOS DO BUZZER
// ============================================================================
void updateActuatorsNonBlocking() {
  unsigned long now = millis();

  if (tempMuteEndMs > 0 && now >= tempMuteEndMs) {
    tempMuteEndMs = 0;
  }

  if (!sysCfg.tiltAlarmArmed && alarmTiltActive) {
    alarmTiltActive = false;
  }

  bool tiltAlarmSignalActive = alarmTiltActive && sysCfg.tiltAlarmArmed;
  bool criticalOrAlert = tiltAlarmSignalActive || alarmGasActive || alarmThermActive || alarmSensorActive ||
                         (currentData.risk_level >= RISK_ALERTA);

  // --------------------------------------------------------------------------
  // 0. SERVO MOTOR SG90 (D13) — Varredura de Teste ou Resposta de Alerta
  // --------------------------------------------------------------------------
  if (servoSweepActive) {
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
  } else if (sysCfg.servoAutoAlertSweep && criticalOrAlert) {
    if (now - lastServoStepMs >= 320UL) {
      lastServoStepMs = now;
      setServoAngle(currentServoAngle < 120 ? 150 : 30, false);
    }
  }

  // --------------------------------------------------------------------------
  // 1. LED VERDE (D25) — Estado Operacional
  // --------------------------------------------------------------------------
  uint8_t maxG = sysCfg.ledGreenPwm;
  switch ((LedGreenMode)sysCfg.ledGreenMode) {
    case LED_G_ON:
      setLedGreenRaw(maxG);
      break;
    case LED_G_OFF:
      setLedGreenRaw(0);
      break;
    case LED_G_PULSE_OP:
      setLedGreenRaw((now < greenPulseEndMs) ? maxG : (uint8_t)(maxG / 12));
      break;
    case LED_G_BLINK_CFG:
      if (now - lastGreenStepMs >= sysCfg.ledGreenBlinkMs) {
        lastGreenStepMs = now;
        greenBlinkState = !greenBlinkState;
      }
      setLedGreenRaw(greenBlinkState ? maxG : 0);
      break;
    case LED_G_BREATH:
    case LED_G_AUTO:
    default:
      if (now < greenPulseEndMs) {
        setLedGreenRaw(maxG);
      } else if (criticalOrAlert && sysCfg.ledGreenMode == LED_G_AUTO) {
        setLedGreenRaw((uint8_t)(maxG / 16));
      } else {
        if (now - lastGreenStepMs >= 28UL) {
          lastGreenStepMs = now;
          greenBreathVal += greenBreathDir;
          int top = max((int)maxG, 20);
          int low = max(top / 12, 4);
          if (greenBreathVal >= top) { greenBreathVal = top; greenBreathDir = -4; }
          if (greenBreathVal <= low) { greenBreathVal = low; greenBreathDir = 4; }
        }
        setLedGreenRaw((uint8_t)greenBreathVal);
      }
      break;
  }

  // --------------------------------------------------------------------------
  // 2. LED AZUL (D26) — Atividade e Comunicação
  // --------------------------------------------------------------------------
  uint8_t maxB = sysCfg.ledBluePwm;
  switch ((LedBlueMode)sysCfg.ledBlueMode) {
    case LED_B_ON:
      setLedBlueRaw(maxB);
      break;
    case LED_B_OFF:
      setLedBlueRaw(0);
      break;
    case LED_B_BLINK_COMM:
    case LED_B_BLINK_TG:
      if (now - lastBlueBlinkMs >= 220UL) {
        lastBlueBlinkMs = now;
        blueBlinkState = !blueBlinkState;
      }
      setLedBlueRaw(blueBlinkState ? maxB : 0);
      break;
    default:
      setLedBlueRaw((now < blueActivityEndMs) ? maxB : 0);
      break;
  }

  // --------------------------------------------------------------------------
  // 3. LED VERMELHO (D27) — Alertas e Alarmes (Política de Segurança Prioritária)
  // --------------------------------------------------------------------------
  uint8_t maxR = sysCfg.ledRedPwm > 0 ? sysCfg.ledRedPwm : 255;
  if (criticalOrAlert) {
    unsigned long period = (tiltAlarmSignalActive || currentData.risk_level == RISK_CRITICO) ? 120UL : 300UL;
    if (now - lastRedStepMs >= period) {
      lastRedStepMs = now;
      redBlinkState = !redBlinkState;
    }
    setLedRedRaw(redBlinkState ? maxR : 15);
  } else {
    switch ((LedRedMode)sysCfg.ledRedMode) {
      case LED_R_ON:
        setLedRedRaw(maxR);
        break;
      case LED_R_BLINK_SLOW:
        if (now - lastRedStepMs >= 750UL) { lastRedStepMs = now; redBlinkState = !redBlinkState; }
        setLedRedRaw(redBlinkState ? maxR : 0);
        break;
      case LED_R_BLINK_FAST:
      case LED_R_ALARM_PAT:
        if (now - lastRedStepMs >= 160UL) { lastRedStepMs = now; redBlinkState = !redBlinkState; }
        setLedRedRaw(redBlinkState ? maxR : 0);
        break;
      case LED_R_ALERT_PAT:
        if (now - lastRedStepMs >= 350UL) { lastRedStepMs = now; redBlinkState = !redBlinkState; }
        setLedRedRaw(redBlinkState ? maxR : 0);
        break;
      case LED_R_AUTO:
      case LED_R_OFF:
      default:
        setLedRedRaw(0);
        break;
    }
  }

  // --------------------------------------------------------------------------
  // 4. SELEÇÃO DE PRIORIDADE SONORA (ALARME REAL > TESTE MANUAL > BIP COLETA)
  // --------------------------------------------------------------------------
  SoundRiskMode desiredMode = SR_IDLE;
  if (tiltAlarmSignalActive) {
    desiredMode = (activeTiltPattern == TILT_PAT_COUNTDOWN) ? SR_TILT_COUNTDOWN : SR_TILT_AMBULANCE;
  } else if (alarmGasActive) {
    desiredMode = SR_GAS_ALARM;
  } else if (alarmThermActive) {
    desiredMode = SR_THERMAL_ALARM;
  } else if (alarmSensorActive) {
    desiredMode = SR_SENSOR_FAIL_ALARM;
  } else if (manualTestMode != SR_IDLE) {
    if (now >= manualTestEndMs) {
      manualTestMode = SR_IDLE;
    } else {
      desiredMode = manualTestMode;
    }
  }

  if (desiredMode != activeSoundMode) {
    activeSoundMode  = desiredMode;
    soundStepCounter = 0;
    soundNextStepMs  = now;
    if (activeSoundMode == SR_TILT_COUNTDOWN || activeSoundMode == SR_TEST_COUNTDOWN) {
      countdownStartMs = now;
    }
  }

  bool isRealAlarm = (activeSoundMode == SR_TILT_AMBULANCE || activeSoundMode == SR_TILT_COUNTDOWN ||
                      activeSoundMode == SR_GAS_ALARM || activeSoundMode == SR_THERMAL_ALARM ||
                      activeSoundMode == SR_SENSOR_FAIL_ALARM);

  bool isTiltSound = (activeSoundMode == SR_TILT_AMBULANCE || activeSoundMode == SR_TILT_COUNTDOWN);
  if (isTiltSound && !sysCfg.tiltSoundEnabled) {
    setBuzzerRaw(false);
    return;
  }
  if (isRealAlarm && !sysCfg.alarmsAudioEnabled) {
    setBuzzerRaw(false);
    return;
  }

  // --------------------------------------------------------------------------
  // 5. EXECUÇÃO DO PADRÃO TEMPORAL DO BUZZER ATIVO 5V (D14)
  // --------------------------------------------------------------------------
  switch (activeSoundMode) {
    case SR_IDLE:
      setBuzzerRaw(now < shortBeepEndMs);
      break;

    case SR_TILT_AMBULANCE:
    case SR_TEST_AMBULANCE:
      if (now >= soundNextStepMs) {
        // Padrao cadenciado distinto do bip de coleta: 3 pulsos medios + pausa longa
        uint8_t phase = soundStepCounter % 6;
        if (phase == 0 || phase == 2 || phase == 4) {
          setBuzzerRaw(true);
          soundNextStepMs = now + 180UL;
        } else if (phase == 1 || phase == 3) {
          setBuzzerRaw(false);
          soundNextStepMs = now + 140UL;
        } else {
          setBuzzerRaw(false);
          soundNextStepMs = now + 520UL;
        }
        soundStepCounter++;
      }
      break;

    case SR_TILT_COUNTDOWN:
    case SR_TEST_COUNTDOWN:
      if (now >= soundNextStepMs) {
        unsigned long cycleElapsed = (now - countdownStartMs) % 4200UL;
        bool nextOn = (soundStepCounter % 2 == 0);
        setBuzzerRaw(nextOn);
        if (nextOn) {
          soundNextStepMs = now + (cycleElapsed > 3000UL ? 35UL : 65UL);
        } else {
          unsigned long gap = 420UL;
          if (cycleElapsed < 3200UL) {
            gap = 420UL - ((cycleElapsed * 375UL) / 3200UL);
          } else {
            gap = 45UL;
          }
          soundNextStepMs = now + gap;
        }
        soundStepCounter++;
      }
      break;

    case SR_GAS_ALARM:
    case SR_TEST_GAS:
      if (now >= soundNextStepMs) {
        bool on = (soundStepCounter % 2 == 0);
        setBuzzerRaw(on);
        soundNextStepMs = now + (on ? 120UL : 80UL);
        soundStepCounter++;
      }
      break;

    case SR_THERMAL_ALARM:
      if (now >= soundNextStepMs) {
        uint8_t p = soundStepCounter % 6;
        bool on = (p == 0 || p == 2 || p == 4);
        setBuzzerRaw(on);
        soundNextStepMs = now + (p == 5 ? 700UL : 140UL);
        soundStepCounter++;
      }
      break;

    case SR_SENSOR_FAIL_ALARM:
      if (now >= soundNextStepMs) {
        bool on = (soundStepCounter % 2 == 0);
        setBuzzerRaw(on);
        soundNextStepMs = now + (on ? 350UL : 3500UL);
        soundStepCounter++;
      }
      break;

    case SR_TEST_SHORT_BEEP:
      setBuzzerRaw(now < (manualTestEndMs - 100UL));
      break;

    case SR_TEST_LONG_BEEP:
      setBuzzerRaw(now < (manualTestEndMs - 100UL));
      break;
  }
}
