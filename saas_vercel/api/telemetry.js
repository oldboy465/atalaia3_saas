import { getSql } from '../lib/db.js';

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store, max-age=0');
  if (req.method !== 'GET') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  try {
    const sql = getSql();

    // Auto-migracao segura e isolada (nunca derruba a consulta)
    try {
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_raw INTEGER DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_voltage DOUBLE PRECISION DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_pct DOUBLE PRECISION DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_lux_est DOUBLE PRECISION DEFAULT 0`;
    } catch (_) {}

    const stationId = String(req.query.station_id || 'ATALAIA-03').slice(0, 32);
    const limit = Math.max(10, Math.min(360, parseInt(req.query.limit || '60', 10) || 60));

    const latestRows = await sql`
      SELECT *
      FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY created_at DESC, id DESC
      LIMIT 1
    `;

    const seriesRows = await sql`
      SELECT
        id,
        sample_seq,
        created_at,
        temperature,
        humidity,
        heat_index,
        dew_point,
        temp_rate_min,
        mq_raw,
        mq_voltage,
        mq_rs_kohm,
        mq_ratio,
        mq_ppm_est,
        mq2_raw,
        mq2_voltage,
        mq2_rs_kohm,
        mq2_ratio,
        mq2_ppm_est,
        servo_angle,
        ldr_raw,
        ldr_voltage,
        ldr_pct,
        ldr_lux_est,
        tilt_active,
        tilt_logic,
        tilt_events,
        risk_level,
        risk_name,
        classifier,
        cpu_temp,
        free_heap,
        wifi_rssi
      FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY created_at DESC, id DESC
      LIMIT ${limit}
    `;

    let eventRows = [];
    try {
      eventRows = await sql`
        SELECT id, device_event_id, uptime_sec, category, severity, source, description, created_at
        FROM device_events
        WHERE station_id = ${stationId}
        ORDER BY created_at DESC, id DESC
        LIMIT 25
      `;
    } catch (_) {}

    const latest = latestRows[0] || null;
    let online = false;
    if (latest && latest.created_at) {
      const ageMs = Date.now() - new Date(latest.created_at).getTime();
      online = ageMs < 45000;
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
