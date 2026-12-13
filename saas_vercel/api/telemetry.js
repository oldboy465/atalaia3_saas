import { sql } from '../lib/db.js';
import { applySecurityHeaders, verifyAdminSession, sanitizeStr } from '../lib/security.js';

function calcAdvancedStats(arr, timestampsSec = []) {
  const n = arr.length;
  if (n < 2) return null;
  const sorted = [...arr].sort((a, b) => a - b);
  const mean = arr.reduce((s, v) => s + v, 0) / n;

  let m2 = 0, m3 = 0, m4 = 0;
  for (let i = 0; i < n; i++) {
    const d = arr[i] - mean;
    const d2 = d * d;
    m2 += d2;
    m3 += d2 * d;
    m4 += d2 * d2;
  }
  const variance = m2 / (n - 1);
  const std = Math.sqrt(Math.max(0, variance));
  const skewness = (std > 1e-6 && n >= 3) ? ((m3 / n) / Math.pow(std, 3)) : 0;
  const kurtosis = (std > 1e-6 && n >= 4) ? (((m4 / n) / Math.pow(std, 4)) - 3) : 0;

  const seMean = std / Math.sqrt(n);
  const ci95Low = mean - 1.96 * seMean;
  const ci95High = mean + 1.96 * seMean;

  let sumDiff = 0;
  for (let i = 1; i < n; i++) sumDiff += (arr[i] - arr[i - 1]);
  const meanDiff = sumDiff / (n - 1);

  let olsSlopeMin = 0;
  if (timestampsSec.length === n && timestampsSec[n - 1] > timestampsSec[0]) {
    const t0 = timestampsSec[0];
    const tMin = timestampsSec.map((t) => (t - t0) / 60);
    const meanT = tMin.reduce((s, v) => s + v, 0) / n;
    let num = 0, den = 0;
    for (let i = 0; i < n; i++) {
      num += (tMin[i] - meanT) * (arr[i] - mean);
      den += (tMin[i] - meanT) ** 2;
    }
    if (den > 1e-6) olsSlopeMin = num / den;
  }

  const q = (p) => {
    const pos = p * (n - 1);
    const lo = Math.floor(pos);
    const hi = Math.ceil(pos);
    return sorted[lo] + (pos - lo) * (sorted[hi] - sorted[lo]);
  };

  return {
    n,
    last: arr[n - 1],
    mean,
    median: q(0.5),
    min: sorted[0],
    max: sorted[n - 1],
    std,
    cv_pct: Math.abs(mean) > 1e-6 ? (std / Math.abs(mean)) * 100 : 0,
    q1: q(0.25),
    q3: q(0.75),
    iqr: q(0.75) - q(0.25),
    skewness,
    kurtosis,
    ci95_low: ci95Low,
    ci95_high: ci95High,
    mean_diff: meanDiff,
    ols_slope_min: olsSlopeMin
  };
}

function calcPearson(x, y) {
  const n = Math.min(x.length, y.length);
  if (n < 4) return 0;
  const mx = x.reduce((s, v) => s + v, 0) / n;
  const my = y.reduce((s, v) => s + v, 0) / n;
  let num = 0, dx2 = 0, dy2 = 0;
  for (let i = 0; i < n; i++) {
    const dx = x[i] - mx;
    const dy = y[i] - my;
    num += dx * dy;
    dx2 += dx * dx;
    dy2 += dy * dy;
  }
  return (dx2 > 1e-9 && dy2 > 1e-9) ? (num / Math.sqrt(dx2 * dy2)) : 0;
}

function calcSpearman(x, y) {
  const n = Math.min(x.length, y.length);
  if (n < 4) return 0;
  const rank = (arr) => arr.map((v) => {
    let less = 0, eq = 0;
    for (let j = 0; j < n; j++) {
      if (arr[j] < v) less++;
      else if (Math.abs(arr[j] - v) < 1e-6) eq++;
    }
    return less + 0.5 * (eq - 1) + 1;
  });
  return calcPearson(rank(x), rank(y));
}

export default async function handler(req, res) {
  applySecurityHeaders(res);
  if (req.method !== 'GET') {
    return res.status(405).json({ ok: false, error: 'Method Not Allowed' });
  }

  const stationId = sanitizeStr(req.query.station || 'ATALAIA-03', 32);
  const limit = Math.min(Math.max(parseInt(req.query.limit || '180', 10), 10), 1000);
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
        mq_raw,
        mq_ratio AS mq_r,
        mq_ppm_est AS mq_e,
        COALESCE(mq2_raw, 0) AS mq2_raw,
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

    const tsArr = series.map((x) => Number(x.ts));
    const tArr = series.map((x) => Number(x.t));
    const hArr = series.map((x) => Number(x.h));
    const dArr = series.map((x) => Number(x.dp));
    const hiArr = series.map((x) => Number(x.hi));
    const m1Arr = series.map((x) => Number(x.mq_r));
    const p1Arr = series.map((x) => Number(x.mq_e));
    const m2Arr = series.map((x) => Number(x.mq2_r));
    const p2Arr = series.map((x) => Number(x.mq2_e));

    const analytics = {
      temp: calcAdvancedStats(tArr, tsArr),
      hum: calcAdvancedStats(hArr, tsArr),
      dew: calcAdvancedStats(dArr, tsArr),
      heat: calcAdvancedStats(hiArr, tsArr),
      mq_ratio: calcAdvancedStats(m1Arr, tsArr),
      mq_ppm: calcAdvancedStats(p1Arr, tsArr),
      mq2_ratio: calcAdvancedStats(m2Arr, tsArr),
      mq2_ppm: calcAdvancedStats(p2Arr, tsArr),
      correlations: {
        tu_pearson: calcPearson(tArr, hArr),
        tu_spearman: calcSpearman(tArr, hArr),
        mq_pearson: calcPearson(m1Arr, m2Arr),
        t_mq135: calcPearson(tArr, m1Arr),
        h_mq2: calcPearson(hArr, m2Arr)
      }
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
