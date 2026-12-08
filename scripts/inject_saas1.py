import os

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
SAAS = os.path.join(ROOT, "saas_vercel")

SCHEMA_SQL = r'''CREATE TABLE IF NOT EXISTS telemetry_samples (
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
'''

PACKAGE_JSON = r'''{
  "name": "atalaia3-saas",
  "version": "6.0.0",
  "private": true,
  "type": "module",
  "dependencies": {
    "@vercel/postgres": "^0.10.0"
  }
}
'''

VERCEL_JSON = r'''{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "X-Frame-Options", "value": "DENY" },
        { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" }
      ]
    }
  ]
}
'''

ENV_EXAMPLE = r'''POSTGRES_URL="postgres://user:pass@host/db?sslmode=require"
DEVICE_API_KEY="gere_uma_chave_aleatoria_segura_de_64_caracteres"
ADMIN_PASSWORD="SuaSenhaForteAqui@2026"
SESSION_SECRET="segredo_hmac_sha256_de_alta_entropia_32_bytes_minimo"
'''

files = {
    os.path.join(ROOT, "sql", "schema.sql"): SCHEMA_SQL,
    os.path.join(SAAS, "package.json"): PACKAGE_JSON,
    os.path.join(SAAS, "vercel.json"): VERCEL_JSON,
    os.path.join(SAAS, ".env.example"): ENV_EXAMPLE,
}

for path, content in files.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.lstrip("\n"))
    print(f"[OK] Gerado {os.path.relpath(path, ROOT)}")