#ifndef SENSORS_H
#define SENSORS_H

#include "Config.h"

// ============================================================================
// AQUISIÇÃO DE SENSORES (DHT22 D4, MQ-135 D34, SW-520D D2), PSICROMETRIA E AMOSTRAGEM (10s)
// ============================================================================

struct Mq135Reading {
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
};

struct TiltMonitorState {
  bool          active;
  bool          rawLogicState;
  uint32_t      eventCount;
  uint32_t      repeatedEventCount;
  uint32_t      accumulatedDurationSec;
  uint32_t      currentEventStartUptime;
  uint32_t      lastEventDurationSec;
  unsigned long stateChangeMs;
  bool          alarmWindowActive;
  uint32_t      alarmRemainingMs;
};

void initSensors();
void updateFastTiltMonitorNonBlocking();
void updateFastOfflineTelemetryNonBlocking();
void executePeriodicSampling10s();

// Controles e consultas do DHT (D4)
const char* getDhtTypeLabel();
uint8_t getActiveDhtModel();
bool setDhtModelConfig(uint8_t model, bool lockModel);

// Controles e consultas do MQ-135 (D34), MQ-2 (D32) e LDR (D35)
Mq135Reading readMq135Detailed(float tempC, float humPct);
Mq135Reading readMq2Detailed(float tempC, float humPct);
LdrReading readLdrDetailed();
void calibrateLdrDark();
void calibrateLdrLight();
bool calibrateMq135CleanAir(float knownCleanAirRatio = 1.0f);
bool calibrateMq2CleanAir(float knownCleanAirRatio = 1.0f);
float getMq135BaselineRatio();
float getMq2BaselineRatio();

// Controles e consultas do SW-520D (D2 - lógica binária com janela de 5s)
TiltMonitorState getTiltMonitorState();
void setTiltAlarmPattern(TiltAlarmPattern pattern);
void setTiltAlarmArmed(bool armed);
void resetTiltCounters();

// Funções psicrométricas
float calculateDewPoint(float tempC, float humPct);
float calculateHeatIndex(float tempC, float humPct);
float calculateThermalComfortIndex(float tempC, float humPct);

#endif // SENSORS_H
