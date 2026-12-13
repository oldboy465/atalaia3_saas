-- ============================================================================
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
