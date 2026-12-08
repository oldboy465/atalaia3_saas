import os

API_DIR = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\api"

COMMAND_JS = r'''import { sql } from '../lib/db.js';
import { applySecurityHeaders, verifyAdminSession, sanitizeStr } from '../lib/security.js';

const ALLOWED_ACTIONS = new Set([
  'arm_tilt', 'disarm_tilt', 'mute', 'unmute',
  'tilt_pattern', 'test_audio', 'led',
  'calibrate_mq', 'clear_storage', 'config', 'reboot'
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
'''

AUTH_JS = r'''import {
  applySecurityHeaders,
  safeCompare,
  checkRateLimit,
  registerLoginFailure,
  clearLoginFailures,
  signSessionToken,
  verifyAdminSession
} from '../lib/security.js';

export default async function handler(req, res) {
  applySecurityHeaders(res);
  const ip = (req.headers['x-forwarded-for'] || req.socket?.remoteAddress || 'unknown').split(',')[0].trim();

  if (req.method === 'GET') {
    return res.status(200).json({ ok: true, authenticated: verifyAdminSession(req) });
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method Not Allowed' });
  }

  const { action, password } = req.body || {};

  if (action === 'logout') {
    res.setHeader('Set-Cookie', 'a3_session=; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=0');
    return res.status(200).json({ ok: true, message: 'Sessao encerrada' });
  }

  if (!checkRateLimit(ip)) {
    return res.status(429).json({ ok: false, error: 'Bloqueio temporario por tentativas excessivas.' });
  }

  const expectedPass = process.env.ADMIN_PASSWORD || '';
  if (!expectedPass || !safeCompare(String(password || ''), expectedPass)) {
    registerLoginFailure(ip);
    return res.status(401).json({ ok: false, error: 'Credenciais invalidas' });
  }

  clearLoginFailures(ip);
  const token = signSessionToken('admin', 14400);
  res.setHeader('Set-Cookie', `a3_session=${token}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=14400`);
  return res.status(200).json({ ok: true, token, message: 'Autenticado com sucesso' });
}
'''

os.makedirs(API_DIR, exist_ok=True)
with open(os.path.join(API_DIR, "command.js"), "w", encoding="utf-8") as f:
    f.write(COMMAND_JS.lstrip("\n"))
with open(os.path.join(API_DIR, "auth.js"), "w", encoding="utf-8") as f:
    f.write(AUTH_JS.lstrip("\n"))

print("[OK] saas_vercel/api/command.js e auth.js gravados com sucesso.")