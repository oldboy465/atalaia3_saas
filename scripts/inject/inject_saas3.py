import os

API_DIR = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\api"

INGEST_JS = r'''import { sql } from '../lib/db.js';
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

    await sql`
      INSERT INTO telemetry_samples (
        station_id, session_id, sample_seq, uptime_sec,
        temperature, humidity, heat_index, dew_point, temp_rate_min,
        mq_raw, mq_voltage, mq_rs_kohm, mq_ratio, mq_ppm_est,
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
'''

TELEMETRY_JS = r'''import { sql } from '../lib/db.js';
import { applySecurityHeaders, verifyAdminSession, sanitizeStr } from '../lib/security.js';

function calcStats(arr) {
  const n = arr.length;
  if (n < 2) return null;
  const sorted = [...arr].sort((a, b) => a - b);
  const mean = arr.reduce((s, v) => s + v, 0) / n;
  const variance = arr.reduce((s, v) => s + (v - mean) ** 2, 0) / (n - 1);
  const std = Math.sqrt(variance);
  const q = (p) => {
    const pos = p * (n - 1);
    const lo = Math.floor(pos);
    const hi = Math.ceil(pos);
    return sorted[lo] + (pos - lo) * (sorted[hi] - sorted[lo]);
  };
  return {
    n,
    mean,
    median: q(0.5),
    min: sorted[0],
    max: sorted[n - 1],
    std,
    cv_pct: Math.abs(mean) > 1e-6 ? (std / Math.abs(mean)) * 100 : 0,
    q1: q(0.25),
    q3: q(0.75),
    iqr: q(0.75) - q(0.25)
  };
}

export default async function handler(req, res) {
  applySecurityHeaders(res);
  if (req.method !== 'GET') {
    return res.status(405).json({ ok: false, error: 'Method Not Allowed' });
  }

  const stationId = sanitizeStr(req.query.station || 'ATALAIA-03', 32);
  const limit = Math.min(Math.max(parseInt(req.query.limit || '120', 10), 10), 1000);
  const isAdmin = verifyAdminSession(req);

  try {
    const { rows: latestRows } = await sql`
      SELECT * FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY recorded_at DESC
      LIMIT 1
    `;

    const { rows: seriesRows } = await sql`
      SELECT
        sample_seq AS seq,
        EXTRACT(EPOCH FROM recorded_at)::BIGINT AS ts,
        uptime_sec AS up,
        temperature AS t,
        humidity AS h,
        heat_index AS hi,
        dew_point AS dp,
        mq_ratio AS mq_r,
        mq_ppm_est AS mq_e,
        tilt_active AS tilt,
        risk_level AS risk,
        cpu_temp,
        free_heap,
        wifi_rssi
      FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY recorded_at DESC
      LIMIT ${limit}
    `;

    const { rows: eventRows } = await sql`
      SELECT id, esp_event_id, uptime_sec AS up, category AS cat, severity AS sev, source AS src, description AS desc, created_at
      FROM device_events
      WHERE station_id = ${stationId}
      ORDER BY created_at DESC
      LIMIT 30
    `;

    const { rows: pendingRows } = await sql`
      SELECT id, action, status, created_at
      FROM device_commands
      WHERE station_id = ${stationId} AND status = 'PENDING'
      ORDER BY id ASC
      LIMIT 10
    `;

    const series = seriesRows.reverse();
    const latest = latestRows[0] || null;

    if (latest) {
      const ageSec = Math.max(0, Math.floor((Date.now() - new Date(latest.recorded_at).getTime()) / 1000));
      latest.age_sec = ageSec;
      latest.online = ageSec <= 35;
      if (!isAdmin) {
        latest.local_ip = '[OCULTO - LOGIN ADMIN]';
        if (latest.lat != null) latest.lat = Number(latest.lat.toFixed(1));
        if (latest.lon != null) latest.lon = Number(latest.lon.toFixed(1));
      }
    }

    const analytics = {
      temp: calcStats(series.map((x) => Number(x.t))),
      hum: calcStats(series.map((x) => Number(x.h))),
      mq_ratio: calcStats(series.map((x) => Number(x.mq_r)))
    };

    return res.status(200).json({
      ok: true,
      authenticated: isAdmin,
      latest,
      series,
      analytics,
      events: eventRows,
      pending_commands: pendingRows
    });
  } catch (err) {
    console.error('[TELEMETRY_ERR]', err.message);
    return res.status(500).json({ ok: false, error: 'Database query failed' });
  }
}
'''

os.makedirs(API_DIR, exist_ok=True)
with open(os.path.join(API_DIR, "ingest.js"), "w", encoding="utf-8") as f:
    f.write(INGEST_JS.lstrip("\n"))
with open(os.path.join(API_DIR, "telemetry.js"), "w", encoding="utf-8") as f:
    f.write(TELEMETRY_JS.lstrip("\n"))

print("[OK] saas_vercel/api/ingest.js e telemetry.js gravados com sucesso.")