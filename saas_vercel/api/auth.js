import {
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
    const session = verifyAdminSession(req);
    return res.status(200).json({ ok: true, authenticated: Boolean(session && session.valid) });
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
