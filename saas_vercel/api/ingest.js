import { sql } from '../lib/db.js';
import { applySecurityHeaders, verifyDeviceKey, sanitizeStr } from '../lib/security.js';

export default async function handler(req, res) {
  applySecurityHeaders(res);
  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method Not Allowed' });
  }
  if (!verifyDeviceKey(req)) {
    return res.status(401).json({ ok: false, error: 'Invalid Device Key' });
  }

  try {
    const b = req.body || {};
    const stationId = sanitizeStr(b.station_id || 'ATALAIA-03', 32);

    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_raw INTEGER DEFAULT 0`;
    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_voltage REAL DEFAULT 0`;
    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_rs_kohm REAL DEFAULT 0`;
    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ratio REAL DEFAULT 1`;
    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ppm_est REAL DEFAULT 0`;
    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_angle SMALLINT DEFAULT 90`;
    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_auto BOOLEAN DEFAULT FALSE`;
    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS collection_beep BOOLEAN DEFAULT TRUE`;
    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS tilt_sound BOOLEAN DEFAULT TRUE`;
    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS night_mute BOOLEAN DEFAULT FALSE`;

    await sql`
      INSERT INTO telemetry_samples (
        station_id, session_id, sample_seq, uptime_sec,
        temperature, humidity, heat_index, dew_point, temp_rate_min,
        mq_raw, mq_voltage, mq_rs_kohm, mq_ratio, mq_ppm_est,
        mq2_raw, mq2_voltage, mq2_rs_kohm, mq2_ratio, mq2_ppm_est,
        servo_angle, servo_auto, collection_beep, tilt_sound, night_mute,
        tilt_active, tilt_logic, tilt_events, tilt_armed, tilt_pattern, buzzer_muted,
        risk_level, risk_name, classifier, dht_model,
        cpu_temp, free_heap, wifi_rssi, local_ip,
        storage_used, storage_cap, location_place, location_city, lat, lon
      ) VALUES (
        ${stationId}, ${Number(b.session_id || 0)}, ${Number(b.sample_seq || 0)}, ${Number(b.uptime_sec || 0)},
        ${Number(b.temperature || 0)}, ${Number(b.humidity || 0)}, ${Number(b.heat_index || 0)},
        ${Number(b.dew_point || 0)}, ${Number(b.temp_rate_min || 0)},
        ${Number(b.mq_raw || 0)}, ${Number(b.mq_voltage || 0)}, ${Number(b.mq_rs_kohm || 0)},
        ${Number(b.mq_ratio || 0)}, ${Number(b.mq_ppm_est || 0)},
        ${Number(b.mq2_raw || 0)}, ${Number(b.mq2_voltage || 0)}, ${Number(b.mq2_rs_kohm || 0)},
        ${Number(b.mq2_ratio || 1)}, ${Number(b.mq2_ppm_est || 0)},
        ${Number(b.servo_angle ?? 90)}, ${Boolean(b.servo_auto)}, ${Boolean(b.collection_beep ?? true)}, ${Boolean(b.tilt_sound ?? true)}, ${Boolean(b.night_mute ?? false)},
        ${Boolean(b.tilt_active)}, ${Boolean(b.tilt_logic)}, ${Number(b.tilt_events || 0)},
        ${Boolean(b.tilt_armed ?? true)}, ${Number(b.tilt_pattern || 0)}, ${Boolean(b.buzzer_muted)},
        ${Number(b.risk_level || 0)}, ${sanitizeStr(b.risk_name || 'NORMAL', 16)},
        ${sanitizeStr(b.classifier || 'AMBIENTE_ESTAVEL', 40)}, ${sanitizeStr(b.dht_model || 'DHT22', 12)},
        ${Number(b.cpu_temp || 0)}, ${Number(b.free_heap || 0)}, ${Number(b.wifi_rssi || 0)},
        ${sanitizeStr(b.local_ip || '', 45)},
        ${Number(b.storage_used || 0)}, ${Number(b.storage_cap || 4320)},
        ${sanitizeStr(b.location_place || '', 120)}, ${sanitizeStr(b.location_city || '', 64)},
        ${b.lat != null ? Number(b.lat) : null}, ${b.lon != null ? Number(b.lon) : null}
      )
    `;

    if (Array.isArray(b.events)) {
      for (const ev of b.events.slice(0, 10)) {
        await sql`
          INSERT INTO device_events (station_id, esp_event_id, uptime_sec, category, severity, source, description)
          VALUES (
            ${stationId}, ${Number(ev.id || 0)}, ${Number(ev.up || 0)},
            ${sanitizeStr(ev.cat || 'SYSTEM', 24)}, ${sanitizeStr(ev.sev || 'INFO', 16)},
            ${sanitizeStr(ev.src || 'ESP32', 24)}, ${sanitizeStr(ev.desc || '', 200)}
          )
          ON CONFLICT (station_id, esp_event_id, uptime_sec) DO NOTHING
        `;
      }
    }

    const { rows: pendingCmds } = await sql`
      UPDATE device_commands
      SET status = 'DISPATCHED', dispatched_at = NOW()
      WHERE id IN (
        SELECT id FROM device_commands
        WHERE station_id = ${stationId} AND status = 'PENDING'
        ORDER BY id ASC
        LIMIT 8
        FOR UPDATE SKIP LOCKED
      )
      RETURNING id, action, payload
    `;

    const commands = pendingCmds.map((c) => ({
      id: c.id,
      action: c.action,
      ...(typeof c.payload === 'object' && c.payload !== null ? c.payload : {})
    }));

    if (Number(b.sample_seq || 0) % 60 === 0) {
      await sql`DELETE FROM telemetry_samples WHERE recorded_at < NOW() - INTERVAL '24 hours'`;
    }

    return res.status(200).json({ ok: true, commands });
  } catch (err) {
    console.error('[INGEST_ERR]', err.message);
    return res.status(500).json({ ok: false, error: 'Internal Server Error' });
  }
}
