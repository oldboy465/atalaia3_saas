CREATE TABLE IF NOT EXISTS telemetry_samples (
  id BIGSERIAL PRIMARY KEY,
  station_id VARCHAR(32) NOT NULL,
  session_id BIGINT NOT NULL,
  sample_seq BIGINT NOT NULL,
  recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  uptime_sec BIGINT NOT NULL,
  temperature REAL NOT NULL,
  humidity REAL NOT NULL,
  heat_index REAL NOT NULL,
  dew_point REAL NOT NULL,
  temp_rate_min REAL NOT NULL,
  mq_raw INTEGER NOT NULL,
  mq_voltage REAL NOT NULL,
  mq_rs_kohm REAL NOT NULL,
  mq_ratio REAL NOT NULL,
  mq_ppm_est REAL NOT NULL,
  tilt_active BOOLEAN NOT NULL DEFAULT FALSE,
  tilt_logic BOOLEAN NOT NULL DEFAULT FALSE,
  tilt_events BIGINT NOT NULL DEFAULT 0,
  tilt_armed BOOLEAN NOT NULL DEFAULT TRUE,
  tilt_pattern SMALLINT NOT NULL DEFAULT 0,
  buzzer_muted BOOLEAN NOT NULL DEFAULT FALSE,
  risk_level SMALLINT NOT NULL DEFAULT 0,
  risk_name VARCHAR(16) NOT NULL,
  classifier VARCHAR(40) NOT NULL,
  dht_model VARCHAR(12) NOT NULL,
  cpu_temp REAL NOT NULL,
  free_heap BIGINT NOT NULL,
  wifi_rssi INTEGER NOT NULL,
  local_ip VARCHAR(45),
  storage_used INTEGER NOT NULL DEFAULT 0,
  storage_cap INTEGER NOT NULL DEFAULT 4320,
  location_place VARCHAR(120),
  location_city VARCHAR(64),
  lat REAL,
  lon REAL
);

CREATE INDEX IF NOT EXISTS idx_telemetry_station_time ON telemetry_samples (station_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS device_events (
  id BIGSERIAL PRIMARY KEY,
  station_id VARCHAR(32) NOT NULL,
  esp_event_id BIGINT NOT NULL,
  uptime_sec BIGINT NOT NULL,
  category VARCHAR(24) NOT NULL,
  severity VARCHAR(16) NOT NULL,
  source VARCHAR(24) NOT NULL,
  description TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (station_id, esp_event_id, uptime_sec)
);

CREATE INDEX IF NOT EXISTS idx_events_station_time ON device_events (station_id, created_at DESC);

CREATE TABLE IF NOT EXISTS device_commands (
  id BIGSERIAL PRIMARY KEY,
  station_id VARCHAR(32) NOT NULL,
  action VARCHAR(32) NOT NULL,
  payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  dispatched_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_commands_pending ON device_commands (station_id, status, id ASC);

ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_raw INTEGER DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_voltage REAL DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_rs_kohm REAL DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ratio REAL DEFAULT 1;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ppm_est REAL DEFAULT 0;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_angle SMALLINT DEFAULT 90;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_auto BOOLEAN DEFAULT FALSE;
ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS collection_beep BOOLEAN DEFAULT TRUE;
