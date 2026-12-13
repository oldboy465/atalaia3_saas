import { sql } from '../lib/db.js';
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
        COALESCE(mq2_ratio, 1) AS mq2_r,
        COALESCE(mq2_ppm_est, 0) AS mq2_e,
        COALESCE(servo_angle, 90) AS srv,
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
      mq_ratio: calcStats(series.map((x) => Number(x.mq_r))),
      mq2_ratio: calcStats(series.map((x) => Number(x.mq2_r))),
      mq2_ppm: calcStats(series.map((x) => Number(x.mq2_e)))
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
