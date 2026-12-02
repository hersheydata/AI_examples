import crypto from 'node:crypto';
import { db } from './db.js';
import { config } from './config.js';

const SESSION_DAYS = 30;
const COOKIE = 'sid';

export function hashPassword(password) {
  const salt = crypto.randomBytes(16);
  const hash = crypto.scryptSync(password, salt, 64);
  return `scrypt:${salt.toString('hex')}:${hash.toString('hex')}`;
}

export function verifyPassword(password, stored) {
  const [, saltHex, hashHex] = String(stored).split(':');
  if (!saltHex || !hashHex) return false;
  const expected = Buffer.from(hashHex, 'hex');
  const actual = crypto.scryptSync(password, Buffer.from(saltHex, 'hex'), expected.length);
  return crypto.timingSafeEqual(expected, actual);
}

const sha256 = (s) => crypto.createHash('sha256').update(s).digest('hex');

export function normalizeEmail(email) {
  return String(email || '').trim().toLowerCase();
}

export function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) && email.length <= 254;
}

export function createUser(email, password, { marketingOptIn = false } = {}) {
  const user = {
    id: crypto.randomUUID(),
    email,
    passwordHash: hashPassword(password),
    marketingOptIn,
    createdAt: new Date().toISOString(),
  };
  db.users.push(user);
  db.save();
  return user;
}

export function findUserByEmail(email) {
  return db.users.find((u) => u.email === email);
}

export function createSession(res, userId) {
  const token = crypto.randomBytes(32).toString('hex');
  const expiresAt = Date.now() + SESSION_DAYS * 86400_000;
  // 만료된 세션 정리
  const now = Date.now();
  for (let i = db.sessions.length - 1; i >= 0; i--) {
    if (db.sessions[i].expiresAt < now) db.sessions.splice(i, 1);
  }
  db.sessions.push({ tokenHash: sha256(token), userId, expiresAt });
  db.save();
  setCookie(res, COOKIE, token, SESSION_DAYS * 86400);
}

export function destroySession(req, res) {
  const token = parseCookies(req)[COOKIE];
  if (token) {
    const h = sha256(token);
    const idx = db.sessions.findIndex((s) => s.tokenHash === h);
    if (idx >= 0) { db.sessions.splice(idx, 1); db.save(); }
  }
  setCookie(res, COOKIE, '', 0);
}

export function currentUser(req) {
  const token = parseCookies(req)[COOKIE];
  if (!token) return null;
  const h = sha256(token);
  const session = db.sessions.find((s) => s.tokenHash === h && s.expiresAt > Date.now());
  if (!session) return null;
  return db.users.find((u) => u.id === session.userId) || null;
}

function parseCookies(req) {
  const out = {};
  for (const part of (req.headers.cookie || '').split(';')) {
    const idx = part.indexOf('=');
    if (idx < 0) continue;
    out[part.slice(0, idx).trim()] = decodeURIComponent(part.slice(idx + 1).trim());
  }
  return out;
}

function setCookie(res, name, value, maxAge) {
  const attrs = [`${name}=${encodeURIComponent(value)}`, 'Path=/', 'HttpOnly', 'SameSite=Lax', `Max-Age=${maxAge}`];
  if (config.secureCookies) attrs.push('Secure');
  const prev = res.getHeader('Set-Cookie');
  res.setHeader('Set-Cookie', [...(prev ? [].concat(prev) : []), attrs.join('; ')]);
}
