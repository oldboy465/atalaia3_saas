#ifndef ACTUATORS_H
#define ACTUATORS_H

#include "Config.h"

// ============================================================================
// CONTROLE INDEPENDENTE DE LEDS (D25, D26, D27) E BUZZER ATIVO 5V (D14)
// ============================================================================

void actuatorsInit();
void updateActuatorsNonBlocking();
uint8_t getActuatorsStateMask();

// Controle individual dos 3 LEDs com PWM e prioridade de segurança
void setLedGreenMode(LedGreenMode mode, uint8_t pwmMax = 255, uint16_t blinkMs = 500);
void setLedBlueMode(LedBlueMode mode, uint8_t pwmMax = 255);
void setLedRedMode(LedRedMode mode, uint8_t pwmMax = 255);

// Pulsos visuais não-bloqueantes para o LED Azul (D26)
void triggerBlueCommBlink(uint16_t durationMs = 160);
void triggerBlueSamplePulse(uint16_t durationMs = 140);
void triggerBlueExportPulse(uint16_t durationMs = 350);
void triggerBlueTelegramBlink(uint16_t durationMs = 220);

// Feedback curto de coleta (não-bloqueante)
void triggerCollectionBeepNonBlocking();

// Controle do Servo Motor SG90 (Pino D13 - LEDC 14-bit @ 50 Hz)
void setServoAngle(uint8_t angle, bool logEvt = true);
uint8_t getServoAngle();
uint32_t getServoLastPulseUs();
void setServoTrimUs(int16_t trimUs);
void triggerServoSweepTest(uint32_t durationMs = 3000);
void setServoAutoAlertEnabled(bool enabled);

// Alarmes independentes (inclinação/estado SW-520D, gás, térmico, falha sensor)
void startTiltAlarm(TiltAlarmPattern pattern);
void stopTiltAlarm();

void startGasAlarm();
void stopGasAlarm();

void startThermalAlarm();
void stopThermalAlarm();

void startSensorFailAlarm();
void stopSensorFailAlarm();

// Testes manuais de áudio (nunca interferem permanentemente em alarmes reais)
void triggerAudioTest(SoundRiskMode testMode, uint32_t durationMs = 3000);
void stopManualAudioTest();

// Silenciamento granular
void setMasterSound(bool enabled);
void setAlarmsAudioEnabled(bool enabled);
void setTiltSoundEnabled(bool enabled);
void setNightMuteEnabled(bool enabled);
void setCollectionBeepEnabled(bool enabled);
void setTemporaryMute(uint32_t durationSec);
void clearTemporaryMute();
bool isTemporaryMuteActive();
uint32_t getTemporaryMuteRemainingSec();
bool isBuzzerSilenced();
void silenceAllBuzzerNow();

#endif // ACTUATORS_H
