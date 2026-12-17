import { getSql } from '../lib/db.js';
import { verifyAdminSession } from '../lib/security.js';

const ALLOWED_ACTIONS = new Set([
  'arm_tilt',
  'disarm_tilt',
  'mute',
  'unmute',
  'tilt_pattern',
  'test_audio',
  'led',
  'calibrate_mq',
  'cal_ldr_dark',
  'cal_ldr_light',
  'servo',
  'beep_collect',
  'tilt_sound',
  'night_mute',
  'clear_storage',
  'config',
  'reboot'
]);

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const auth = verifyAdminSession(req);
  const isAuthorized = (auth === true) || Boolean(auth && auth.valid);
  if (!isAuthorized) {
    return res.status(401).json({ ok: false, error: 'Sessao administrativa invalida ou expirada' });
  }

  try {
    const body = typeof req.body === 'string' ? JSON.parse(req.body) : (req.body || {});
    const stationId = String(body.station_id || 'ATALAIA-03').slice(0, 32);
    const payload = body.payload || {};
    const action = String(payload.action || '');

    if (!ALLOWED_ACTIONS.has(action)) {
      return res.status(400).json({ ok: false, error: `Acao nao permitida: ${action}` });
    }

    const sql = getSql();
    const inserted = await sql`
      INSERT INTO device_commands (station_id, action, payload, status)
      VALUES (${stationId}, ${action}, ${JSON.stringify(payload)}::jsonb, 'PENDING')
      RETURNING id, created_at
    `;

    return res.status(200).json({
      ok: true,
      command_id: inserted[0]?.id,
      action,
      message: `Comando '${action}' enfileirado para ${stationId}`
    });
  } catch (err) {
    console.error('[COMMAND_ERR]', err);
    return res.status(500).json({ ok: false, error: err.message || 'Erro ao enfileirar comando' });
  }
}
