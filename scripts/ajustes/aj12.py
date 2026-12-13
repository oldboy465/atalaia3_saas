import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
SAAS_DIR = os.path.join(ROOT, "saas_vercel")
SAAS_LIB = os.path.join(SAAS_DIR, "lib")
SAAS_API = os.path.join(SAAS_DIR, "api")


def write_utf8(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))
    print(f"[OK] Gravado: {os.path.relpath(path, ROOT)}")


# 1. lib/db.js universal (exporta getSql e sql para compatibilidade total)
DB_JS = r'''import { neon } from '@neondatabase/serverless';

export function getSql() {
  const url = process.env.POSTGRES_URL || process.env.DATABASE_URL;
  if (!url) {
    throw new Error('POSTGRES_URL nao configurada no ambiente Vercel');
  }
  return neon(url);
}

export const sql = (...args) => getSql()(...args);
'''

# 2. api/ingest.js com auto-migracao segura + gravacao completa (MQ135, MQ2, LDR, Servo)
INGEST_JS = r'''import { getSql } from '../lib/db.js';

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const devKey = req.headers['x-device-key'] || '';
  const expectedKey = process.env.DEVICE_API_KEY || '';
  if (!expectedKey || devKey !== expectedKey) {
    return res.status(401).json({ ok: false, error: 'Invalid device key' });
  }

  try {
    const sql = getSql();
    const body = typeof req.body === 'string' ? JSON.parse(req.body) : (req.body || {});
    const stationId = String(body.station_id || req.headers['x-station-id'] || 'ATALAIA-03').slice(0, 32);

    // Garante colunas novas sem bloquear a ingestao
    try {
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_raw INTEGER DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_voltage DOUBLE PRECISION DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_rs_kohm DOUBLE PRECISION DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ratio DOUBLE PRECISION DEFAULT 1.0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ppm_est DOUBLE PRECISION DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_angle INTEGER DEFAULT 90`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_raw INTEGER DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_voltage DOUBLE PRECISION DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_pct DOUBLE PRECISION DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_lux_est DOUBLE PRECISION DEFAULT 0`;
    } catch (_) {}

    await sql`
      INSERT INTO telemetry_samples (
        station_id, firmware, session_id, sample_seq, device_unix_ts, uptime_sec,
        temperature, humidity, heat_index, dew_point, temp_rate_min,
        mq_raw, mq_voltage, mq_rs_kohm, mq_ratio, mq_ppm_est, mq_cal,
        mq2_raw, mq2_voltage, mq2_rs_kohm, mq2_ratio, mq2_ppm_est, servo_angle,
        ldr_raw, ldr_voltage, ldr_pct, ldr_lux_est,
        tilt_active, tilt_logic, tilt_events, tilt_armed, tilt_pattern, buzzer_muted,
        risk_level, risk_name, classifier, dht_model,
        cpu_temp, free_heap, wifi_rssi, local_ip, storage_used, storage_cap,
        location_place, location_city, lat, lon
      ) VALUES (
        ${stationId},
        ${String(body.firmware || '6.2.0-SAAS').slice(0, 24)},
        ${Number(body.session_id || 0)},
        ${Number(body.sample_seq || 0)},
        ${Number(body.unix_timestamp || 0)},
        ${Number(body.uptime_sec || 0)},
        ${Number(body.temperature ?? 0)},
        ${Number(body.humidity ?? 0)},
        ${Number(body.heat_index ?? 0)},
        ${Number(body.dew_point ?? 0)},
        ${Number(body.temp_rate_min ?? 0)},
        ${Math.round(Number(body.mq_raw ?? 0))},
        ${Number(body.mq_voltage ?? 0)},
        ${Number(body.mq_rs_kohm ?? 0)},
        ${Number(body.mq_ratio ?? 1)},
        ${Number(body.mq_ppm_est ?? 0)},
        ${Boolean(body.mq_cal)},
        ${Math.round(Number(body.mq2_raw ?? 0))},
        ${Number(body.mq2_voltage ?? 0)},
        ${Number(body.mq2_rs_kohm ?? 0)},
        ${Number(body.mq2_ratio ?? 1)},
        ${Number(body.mq2_ppm_est ?? 0)},
        ${Math.round(Number(body.servo_angle ?? 90))},
        ${Math.round(Number(body.ldr_raw ?? 0))},
        ${Number(body.ldr_voltage ?? 0)},
        ${Number(body.ldr_pct ?? 0)},
        ${Number(body.ldr_lux_est ?? 0)},
        ${Boolean(body.tilt_active)},
        ${Boolean(body.tilt_logic)},
        ${Math.round(Number(body.tilt_events ?? 0))},
        ${body.tilt_armed !== undefined ? Boolean(body.tilt_armed) : true},
        ${Math.round(Number(body.tilt_pattern ?? 0))},
        ${Boolean(body.buzzer_muted)},
        ${Math.round(Number(body.risk_level ?? 0))},
        ${String(body.risk_name || 'NORMAL').slice(0, 24)},
        ${String(body.classifier || 'AMBIENTE_ESTAVEL').slice(0, 48)},
        ${String(body.dht_model || 'DHT22').slice(0, 16)},
        ${Number(body.cpu_temp ?? 0)},
        ${Math.round(Number(body.free_heap ?? 0))},
        ${Math.round(Number(body.wifi_rssi ?? 0))},
        ${String(body.local_ip || '').slice(0, 32)},
        ${Math.round(Number(body.storage_used ?? 0))},
        ${Math.round(Number(body.storage_cap ?? 4320))},
        ${body.location_place ? String(body.location_place).slice(0, 96) : null},
        ${body.location_city ? String(body.location_city).slice(0, 64) : null},
        ${body.lat !== undefined ? Number(body.lat) : null},
        ${body.lon !== undefined ? Number(body.lon) : null}
      )
    `;

    // Grava eventos recebidos no lote
    if (Array.isArray(body.events) && body.events.length > 0) {
      for (const ev of body.events.slice(0, 10)) {
        await sql`
          INSERT INTO device_events (station_id, device_event_id, uptime_sec, category, severity, source, description)
          VALUES (
            ${stationId},
            ${Number(ev.id || 0)},
            ${Number(ev.up || 0)},
            ${String(ev.cat || 'SYSTEM').slice(0, 24)},
            ${String(ev.sev || 'INFO').slice(0, 24)},
            ${String(ev.src || 'ESP32').slice(0, 24)},
            ${String(ev.desc || '').slice(0, 240)}
          )
        `;
      }
    }

    // Piggyback: busca e marca comandos pendentes para o ESP32
    let commands = [];
    try {
      const pending = await sql`
        UPDATE device_commands
        SET status = 'SENT', executed_at = NOW()
        WHERE id IN (
          SELECT id FROM device_commands
          WHERE station_id = ${stationId} AND status = 'PENDING'
          ORDER BY created_at ASC
          LIMIT 5
        )
        RETURNING payload
      `;
      commands = pending.map((r) => r.payload);
    } catch (_) {}

    return res.status(200).json({ ok: true, commands });
  } catch (err) {
    console.error('[INGEST_ERR]', err);
    return res.status(500).json({ ok: false, error: err.message || 'Ingest failed' });
  }
}
'''

# 3. api/telemetry.js resiliente (leitura direta sem depender de colunas ausentes)
TELEMETRY_JS = r'''import { getSql } from '../lib/db.js';

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store, max-age=0');
  if (req.method !== 'GET') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  try {
    const sql = getSql();
    const stationId = String(req.query.station_id || 'ATALAIA-03').slice(0, 32);
    const limit = Math.max(10, Math.min(360, parseInt(req.query.limit || '60', 10) || 60));

    const latestRows = await sql`
      SELECT *
      FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY id DESC
      LIMIT 1
    `;

    const seriesRows = await sql`
      SELECT *
      FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY id DESC
      LIMIT ${limit}
    `;

    let eventRows = [];
    try {
      eventRows = await sql`
        SELECT id, device_event_id, uptime_sec, category, severity, source, description, created_at
        FROM device_events
        WHERE station_id = ${stationId}
        ORDER BY id DESC
        LIMIT 25
      `;
    } catch (_) {}

    const latest = latestRows[0] || null;
    let online = false;
    if (latest && latest.created_at) {
      online = (Date.now() - new Date(latest.created_at).getTime()) < 45000;
    }

    const orderedSeries = seriesRows.reverse().map((r, idx) => ({
      id: r.id,
      sample_seq: r.sample_seq ?? (idx + 1),
      seq: r.sample_seq ?? (idx + 1),
      created_at: r.created_at,
      ts: r.created_at,
      temperature: Number(r.temperature ?? 0),
      t: Number(r.temperature ?? 0),
      humidity: Number(r.humidity ?? 0),
      h: Number(r.humidity ?? 0),
      heat_index: Number(r.heat_index ?? r.temperature ?? 0),
      hi: Number(r.heat_index ?? r.temperature ?? 0),
      dew_point: Number(r.dew_point ?? 0),
      dp: Number(r.dew_point ?? 0),
      mq_raw: Number(r.mq_raw ?? 0),
      mq_ratio: Number(r.mq_ratio ?? 1),
      mq_r: Number(r.mq_ratio ?? 1),
      mq_ppm_est: Number(r.mq_ppm_est ?? 0),
      mq2_raw: Number(r.mq2_raw ?? 0),
      mq2_ratio: Number(r.mq2_ratio ?? 1),
      mq2_r: Number(r.mq2_ratio ?? 1),
      mq2_ppm_est: Number(r.mq2_ppm_est ?? 0),
      ldr_raw: Number(r.ldr_raw ?? 0),
      ldr_voltage: Number(r.ldr_voltage ?? 0),
      ldr_pct: Number(r.ldr_pct ?? 0),
      ldr: Number(r.ldr_pct ?? 0),
      ldr_lux_est: Number(r.ldr_lux_est ?? 0),
      servo_angle: Number(r.servo_angle ?? 90),
      tilt_active: Boolean(r.tilt_active),
      cpu_temp: Number(r.cpu_temp ?? 0),
      cpu: Number(r.cpu_temp ?? 0),
      free_heap: Number(r.free_heap ?? 0),
      wifi_rssi: Number(r.wifi_rssi ?? -70),
      rssi: Number(r.wifi_rssi ?? -70)
    }));

    return res.status(200).json({
      ok: true,
      online,
      latest,
      series: orderedSeries,
      events: eventRows
    });
  } catch (err) {
    console.error('[TELEMETRY_ERR]', err);
    return res.status(500).json({ ok: false, error: err.message || 'Erro interno' });
  }
}
'''


def main():
    write_utf8(os.path.join(SAAS_LIB, "db.js"), DB_JS)
    write_utf8(os.path.join(SAAS_API, "ingest.js"), INGEST_JS)
    write_utf8(os.path.join(SAAS_API, "telemetry.js"), TELEMETRY_JS)

    for cmd in [
        ["git", "add", "."],
        ["git", "commit", "-m", "fix(v6.2-aj12): corrige db.js, ingest.js e telemetry.js no Vercel"],
        ["git", "push", "origin", "main"]
    ]:
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        print(f"[{'OK' if res.returncode == 0 else 'INFO'}] {' '.join(cmd)}")


if __name__ == "__main__":
    main()