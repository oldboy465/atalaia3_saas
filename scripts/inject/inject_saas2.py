import os

LIB_DIR = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\lib"

DB_JS = r'''import { sql } from '@vercel/postgres';
export { sql };
'''

SECURITY_JS = r'''import crypto from 'node:crypto';

const loginAttempts = new Map();

export function applySecurityHeaders(res) {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Frame-Options', 'DENY');
}

export function safeCompare(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string') return false;
  const bufA = Buffer.from(a, 'utf8');
  const bufB = Buffer.from(b, 'utf8');
  if (bufA.length !== bufB.length) return false;
  return crypto.timingSafeEqual(bufA, bufB);
}

export function verifyDeviceKey(req) {
  const expected = process.env.DEVICE_API_KEY || '';
  const provided = req.headers['x-device-key'] || '';
  if (!expected || expected.length < 16) return false;
  return safeCompare(String(provided), expected);
}

export function checkRateLimit(ip) {
  const now = Date.now();
  const entry = loginAttempts.get(ip) || { count: 0, lockedUntil: 0 };
  if (entry.lockedUntil > now) return false;
  if (entry.lockedUntil && now >= entry.lockedUntil) {
    loginAttempts.delete(ip);
  }
  return true;
}

export function registerLoginFailure(ip) {
  const now = Date.now();
  const entry = loginAttempts.get(ip) || { count: 0, lockedUntil: 0 };
  entry.count += 1;
  if (entry.count >= 5) {
    entry.lockedUntil = now + 180000;
  }
  loginAttempts.set(ip, entry);
}

export function clearLoginFailures(ip) {
  loginAttempts.delete(ip);
}

export function signSessionToken(role = 'admin', ttlSec = 14400) {
  const secret = process.env.SESSION_SECRET || 'fallback_dev_secret_change_in_prod';
  const payload = JSON.stringify({ role, exp: Math.floor(Date.now() / 1000) + ttlSec });
  const b64 = Buffer.from(payload).toString('base64url');
  const sig = crypto.createHmac('sha256', secret).update(b64).digest('base64url');
  return `${b64}.${sig}`;
}

export function verifyAdminSession(req) {
  const secret = process.env.SESSION_SECRET || 'fallback_dev_secret_change_in_prod';
  const cookieHeader = req.headers.cookie || '';
  const match = cookieHeader.match(/(?:^|;\s*)a3_session=([^;]+)/);
  const bearer = (req.headers.authorization || '').replace(/^Bearer\s+/i, '');
  const token = match ? match[1] : bearer;
  if (!token || !token.includes('.')) return false;

  const [b64, sig] = token.split('.');
  const expectedSig = crypto.createHmac('sha256', secret).update(b64).digest('base64url');
  if (!safeCompare(sig, expectedSig)) return false;

  try {
    const parsed = JSON.parse(Buffer.from(b64, 'base64url').toString('utf8'));
    return parsed.role === 'admin' && parsed.exp > Math.floor(Date.now() / 1000);
  } catch {
    return false;
  }
}

export function sanitizeStr(v, maxLen = 64) {
  return String(v ?? '').replace(/[<>"']/g, '').trim().slice(0, maxLen);
}
'''

os.makedirs(LIB_DIR, exist_ok=True)
with open(os.path.join(LIB_DIR, "db.js"), "w", encoding="utf-8") as f:
    f.write(DB_JS.lstrip("\n"))
with open(os.path.join(LIB_DIR, "security.js"), "w", encoding="utf-8") as f:
    f.write(SECURITY_JS.lstrip("\n"))

print("[OK] saas_vercel/lib/db.js e security.js gravados com sucesso.")