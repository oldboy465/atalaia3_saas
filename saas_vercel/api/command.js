import { sql } from '../lib/db.js';
import { applySecurityHeaders, verifyAdminSession, sanitizeStr } from '../lib/security.js';

const ALLOWED_ACTIONS = new Set([
  'arm_tilt', 'disarm_tilt', 'mute', 'unmute',
  'tilt_pattern', 'test_audio', 'led',
  'calibrate_mq', 'clear_storage', 'config', 'reboot',
  'servo', 'beep_collect', 'tilt_sound', 'night_mute'
]);

export default async function handler(req, res) {
  applySecurityHeaders(res);
  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method Not Allowed' });
  }
  if (!verifyAdminSession(req)) {
    return res.status(401).json({ ok: false, error: 'Sessao administrativa requerida' });
  }

  const body = req.body || {};
  const stationId = sanitizeStr(body.station_id || 'ATALAIA-03', 32);
  const action = sanitizeStr(body.action || '', 32);

  if (!ALLOWED_ACTIONS.has(action)) {
    return res.status(400).json({ ok: false, error: 'Acao nao permitida' });
  }

  const payload = {};
  if (body.pattern !== undefined) payload.pattern = Number(body.pattern) === 1 ? 1 : 0;
  if (body.type !== undefined) payload.type = sanitizeStr(body.type, 16);
  if (body.led !== undefined) payload.led = sanitizeStr(body.led, 10);
  if (body.mode !== undefined) payload.mode = Number(body.mode);
  if (body.pwm !== undefined) payload.pwm = Math.min(255, Math.max(0, Number(body.pwm)));
  if (body.gas_thresh !== undefined) payload.gas_thresh = Number(body.gas_thresh);
  if (body.temp_crit !== undefined) payload.temp_crit = Number(body.temp_crit);
  if (body.debounce_ms !== undefined) payload.debounce_ms = Number(body.debounce_ms);
  if (body.collection_beep !== undefined) payload.collection_beep = Boolean(body.collection_beep);
  if (body.angle !== undefined) payload.angle = Math.min(180, Math.max(0, Number(body.angle)));
  if (body.sweep !== undefined) payload.sweep = Boolean(body.sweep);
  if (body.auto_alert !== undefined) payload.auto_alert = Boolean(body.auto_alert);
  if (body.enabled !== undefined) payload.enabled = Boolean(body.enabled);

  try {
    const { rows } = await sql`
      INSERT INTO device_commands (station_id, action, payload, status)
      VALUES (${stationId}, ${action}, ${JSON.stringify(payload)}::jsonb, 'PENDING')
      RETURNING id, action, status, created_at
    `;
    return res.status(200).json({
      ok: true,
      message: `Comando '${action}' enfileirado (entrega <=10s).`,
      command: rows[0]
    });
  } catch (err) {
    console.error('[CMD_ERR]', err.message);
    return res.status(500).json({ ok: false, error: 'Falha ao enfileirar comando' });
  }
}
