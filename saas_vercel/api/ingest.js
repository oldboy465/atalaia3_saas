import { getSql } from '../lib/db.js';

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
