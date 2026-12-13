#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <esp_system.h>
#include <DHT.h>

#ifndef D2
  #define D2  2
#endif
#ifndef D4
  #define D4  4
#endif
#ifndef D13
  #define D13 13
#endif
#ifndef D14
  #define D14 14
#endif
#ifndef D23
  #define D23 23
#endif
#ifndef D25
  #define D25 25
#endif
#ifndef D26
  #define D26 26
#endif
#ifndef D27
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
#define PIN_LED_VERMELHO          D27

#define DHT_SENSOR_TYPE             DHT22
#define DHT_MIN_READ_INTERVAL_MS    2200UL
#define DHT_MAX_RETRIES             4

#define TILT_DEFAULT_ACTIVE_LOW     true
#define TILT_DEFAULT_DEBOUNCE_MS    350UL
#define TILT_DEFAULT_STABILIZE_MS   4000UL

// Divisor resistivo: 6,03 kOhm (4k7 + 1k + 330R) serie / 10 kOhm GND -> fator 1.603f
#define MQ135_VOLTAGE_DIVIDER_RATIO 1.603f
#define MQ135_ADC_MAX               4095.0f
#define MQ135_ADC_VREF              3.3f
#define MQ135_VCC_SENSOR            5.0f
#define MQ135_RL_KOHM               10.0f
#define MQ135_RO_DEFAULT_KOHM       14.5f
#define MQ2_VOLTAGE_DIVIDER_RATIO   1.603f
#define MQ2_RL_KOHM                 10.0f
#define MQ2_RO_DEFAULT_KOHM         11.5f
#define LDR_SERIES_RESISTOR_KOHM    10.0f
#define LDR_DARK_RAW_DEFAULT        2850
#define LDR_LIGHT_RAW_DEFAULT       3980
#define GAS_PPM_MIN_ALLOWED         10.0f
#define GAS_PPM_MAX_ALLOWED         5000.0f
#define GAS_HYSTERESIS_DEFAULT      45.0f
#define DEFAULT_WARMUP_MS           300000UL

#define THERMAL_RATE_TRIGGER_C_MIN  2.2f
#define THERMAL_WINDOW_SAMPLES      12

#define LEDC_CH_LED_VERDE           0
#define LEDC_CH_LED_AZUL            1
#define LEDC_CH_LED_VERMELHO        2
#define LEDC_CH_SERVO_SG90          4
#define PWM_FREQ_LED                5000
#define PWM_RES_BITS                8
#define PWM_FREQ_SERVO              50
#define PWM_RES_SERVO_BITS          14
#define SERVO_MIN_US                550
#define SERVO_MAX_US                2400

#define RING_BUFFER_SIZE            4320U
#define RAM_BATCH_SIZE              6U
#define FILE_BUFFER                 "/atalaia_v6_ring.bin"
#define FILE_META                   "/atalaia_v6_meta.bin"
#define FILE_EVENTS                 "/atalaia_v6_events.bin"
#define FILE_CONFIG                 "/atalaia_v6_cfg.json"
#define FILE_SECRETS                "/atalaia_v6_sec.json"
#define FILE_WIFI_LIST              "/atalaia_v6_wifi.json"
#define FILE_GEO_CACHE              "/atalaia_v6_geo.json"

#define STORAGE_MAGIC_HEADER        0x41543630UL
#define STORAGE_FORMAT_VERSION      6

#define MAX_EVENT_LOGS              80
#define MAX_SAVED_WIFI_NETWORKS     5
#define MAX_WEB_SESSIONS            4
#define WEB_SESSION_TTL_MS          1800000UL

// Placeholders SaaS Vercel (provisionar via Serial PROV_SAAS)
#define SAAS_INGEST_URL_DEFAULT     "https://seu-projeto.vercel.app/api/ingest"
#define SAAS_API_KEY_DEFAULT        "troque_esta_chave_dispositivo_64chars"
#define WEB_ADMIN_PASSWORD_DEFAULT   "undertaker"

enum PrivacyMode {
  PRIVACY_PUBLIC    = 0,
  PRIVACY_DEMO      = 1,
  PRIVACY_TECHNICAL = 2,
  PRIVACY_ADMIN     = 3
};

enum LedGreenMode {
  LED_G_AUTO        = 0,
  LED_G_ON          = 1,
  LED_G_OFF         = 2,
  LED_G_BREATH      = 3,
  LED_G_PULSE_OP    = 4,
  LED_G_BLINK_CFG   = 5
};

enum LedBlueMode {
  LED_B_AUTO        = 0,
  LED_B_ON          = 1,
  LED_B_OFF         = 2,
  LED_B_BLINK_COMM  = 3,
  LED_B_PULSE_SAMP  = 4,
  LED_B_PULSE_EXP   = 5,
  LED_B_PULSE_CONN  = 6,
  LED_B_BLINK_TG    = 7
};

enum LedRedMode {
  LED_R_AUTO        = 0,
  LED_R_ON          = 1,
  LED_R_OFF         = 2,
  LED_R_BLINK_SLOW  = 3,
  LED_R_BLINK_FAST  = 4,
  LED_R_ALERT_PAT   = 5,
  LED_R_ALARM_PAT   = 6
};

enum TiltAlarmPattern {
  TILT_PAT_AMBULANCE = 0,
  TILT_PAT_COUNTDOWN = 1
};

enum SoundRiskMode {
  SR_IDLE = 0,
  SR_TILT_AMBULANCE,
  SR_TILT_COUNTDOWN,
  SR_GAS_ALARM,
  SR_THERMAL_ALARM,
  SR_SENSOR_FAIL_ALARM,
  SR_TEST_SHORT_BEEP,
  SR_TEST_LONG_BEEP,
  SR_TEST_AMBULANCE,
  SR_TEST_COUNTDOWN,
  SR_TEST_GAS
};

enum RiskLevel {
  RISK_NORMAL   = 0,
  RISK_ATENCAO  = 1,
  RISK_ALERTA   = 2,
  RISK_CRITICO  = 3
};

inline const char* getRiskLevelName(RiskLevel level) {
  switch (level) {
    case RISK_CRITICO: return "CRITICO";
    case RISK_ALERTA:  return "ALERTA";
    case RISK_ATENCAO: return "ATENCAO";
    default:           return "NORMAL";
  }
}

enum DataQuality {
  DATA_VALID    = 0,
  DATA_SUSPECT  = 1,
  DATA_INVALID  = 2
};

enum SensorHealthState {
  SENSOR_OK        = 0,
  SENSOR_WARMING   = 1,
  SENSOR_DEGRADED  = 2,
  SENSOR_FAIL      = 3
};

enum ClassifierState {
  CLS_AMBIENTE_ESTAVEL         = 0,
  CLS_CONDENSACAO_ORVALHO_CRIT = 1,
  CLS_ANOMALIA_TERMICA         = 2,
  CLS_ALTERACAO_GASES          = 3,
  CLS_MOVIMENTO_DETECTADO      = 4,
  CLS_FALHA_SENSOR             = 5
};

enum EventCategory {
  EVT_BOOT = 0,
  EVT_SYSTEM,
  EVT_SENSOR,
  EVT_MOTION,
  EVT_ALARM,
  EVT_AUDIO,
  EVT_LED,
  EVT_WIFI,
  EVT_TELEGRAM,
  EVT_STORAGE,
  EVT_EXPORT,
  EVT_SECURITY,
  EVT_DIAGNOSTICS
};

struct __attribute__((packed)) SensorData {
  uint32_t sample_seq;
  uint32_t session_id;
  uint32_t unix_timestamp;
  uint32_t uptime_sec;

  float    temperature;
  float    humidity;
  float    heat_index;
  float    dew_point;
  float    temp_rate_minute;

  int32_t  mq135_raw;
  float    mq135_voltage;
  float    mq135_rs_kohm;
  float    mq135_ratio;
  float    mq135_ppm_est;

  int32_t  mq2_raw;
  float    mq2_voltage;
  float    mq2_rs_kohm;
  float    mq2_ratio;
  float    mq2_ppm_est;
  uint8_t  mq2_state;
  uint8_t  servo_angle;

  int32_t  ldr_raw;
  float    ldr_voltage;
  float    ldr_pct;
  float    ldr_lux_est;
  uint8_t  ldr_state;

  float    cpu_temp;
  uint32_t free_heap;
  int8_t   wifi_rssi;

  uint8_t  dht_state;
  uint8_t  mq_state;
  uint8_t  tilt_state;
  uint8_t  risk_level;
  uint8_t  classifier_state;
  uint8_t  data_quality;
  uint8_t  conn_flags;
  uint8_t  actuators_mask;
  uint16_t crc16;
  uint8_t  reserved[2];
};

struct __attribute__((packed)) StorageHeader {
  uint32_t magic;
  uint16_t version;
  uint16_t record_size;
  uint32_t capacity;
  uint32_t reserved;
};

struct __attribute__((packed)) RingMeta {
  uint32_t head_index;
  uint32_t total_saved;
  uint32_t next_sample_seq;
  uint32_t valid_count;
  uint32_t invalid_count;
  uint32_t export_count;
  uint32_t clear_count;
  uint32_t boot_count;
  uint32_t last_export_ts;
  uint32_t crc32;
};

struct SystemConfig {
  char     stationId[24];
  uint8_t  dhtModel;
  bool     dhtLocked;
  bool     tiltActiveLow;
  uint32_t tiltDebounceMs;
  uint32_t tiltStabilizeMs;
  uint8_t  tiltAlarmPattern;
  bool     tiltAlarmArmed;

  float    mq135R0Kohm;
  bool     mq135Calibrated;
  float    gasAttentionRatio;
  float    gasAlertRatio;
  float    gasCriticalRatio;
  float    gasAlertThresholdPpm;
  float    gasHysteresisPpm;
  uint32_t warmupDurationMs;

  float    mq2R0Kohm;
  bool     mq2Calibrated;
  float    mq2AlertRatio;
  float    mq2AlertThresholdPpm;
  uint8_t  servoDefaultAngle;
  bool     servoAutoAlertSweep;
  int16_t  servoTrimUs;
  int32_t  ldrDarkRaw;
  int32_t  ldrLightRaw;

  float    tempAttentionC;
  float    tempAlertC;
  float    tempCriticalC;
  float    tempHysteresisC;
  float    thermalRateTrigger;

  bool     masterSoundEnabled;
  bool     alarmsAudioEnabled;
  bool     tiltSoundEnabled;
  bool     nightMuteEnabled;
  bool     collectionBeepEnabled;
  uint16_t beepPulseMs;

  uint8_t  ledGreenMode;
  uint8_t  ledBlueMode;
  uint8_t  ledRedMode;
  uint8_t  ledGreenPwm;
  uint8_t  ledBluePwm;
  uint8_t  ledRedPwm;
  uint16_t ledGreenBlinkMs;

  uint8_t  privacyMode;
  bool     privacyShowIp;
  bool     privacyShowLocation;
  bool     privacyShowWifi;
  uint16_t tgChartIntervalMin;
  uint16_t tgReportIntervalMin;

  bool     notifyGas;
  bool     notifyThermal;
  bool     notifyAbruptChange;
  bool     notifySensorFail;
  bool     notifyMotion;
  bool     notifyDisconnect;
  bool     notifyReconnect;
  bool     notifyLowHeap;
  bool     notifyStorage;
  bool     notifyTelegramFail;
  uint32_t alertCooldownSec;

  char     remoteEndpoint[128];
  bool     remoteTelemetryEnabled;
  char     csvSeparator;
};

extern WebServer     server;
extern DNSServer     dnsServer;
extern SystemConfig  sysCfg;
extern SensorData    currentData;
extern RingMeta      ringMeta;
extern uint32_t      currentSessionId;

extern const char*   AP_SSID;
extern const char*   MDNS_HOSTNAME;
extern const byte    DNS_PORT;
extern const IPAddress AP_IP;
extern const IPAddress AP_NETMASK;

extern bool          ntpSynced;
extern unsigned long lastSampleTime;

#endif
