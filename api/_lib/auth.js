import { createHash, randomBytes, scrypt as scryptCb, timingSafeEqual } from 'node:crypto';
import { promisify } from 'node:util';
import { one, q } from './db.js';
import { HttpError } from './http.js';

const scrypt = promisify(scryptCb);
export const COOKIE = 'ey_session';
const WEB_DAYS = 7;
const DEVICE_DAYS = 365;

export async function hashPassword(pw) {
  const salt = randomBytes(16);
  const key = await scrypt(pw, salt, 64);
  return `scrypt$${salt.toString('base64')}$${key.toString('base64')}`;
}

export async function verifyPassword(pw, stored) {
  const [alg, salt, key] = String(stored).split('$');
  if (alg !== 'scrypt' || !salt || !key) return false;
  const want = Buffer.from(key, 'base64');
  const got = await scrypt(String(pw), Buffer.from(salt, 'base64'), want.length);
  return timingSafeEqual(want, got);
}

export const sha256 = (s) => createHash('sha256').update(s).digest('hex');
export const newToken = () => randomBytes(32).toString('base64url');

export async function createSession(userId, kind, label = null) {
  const token = newToken();
  const days = kind === 'web' ? WEB_DAYS : DEVICE_DAYS;
  await q(`insert into sessions (token_hash, user_id, kind, label, expires_at) values ($1, $2, $3, $4, now() + ($5 || ' days')::interval)`,
    [sha256(token), userId, kind, label, String(days)]);
  return token;
}

export function sessionCookie(token) {
  return `${COOKIE}=${token}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${WEB_DAYS * 86400}`;
}
export const clearCookie = () => `${COOKIE}=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0`;

function tokenOf(req) {
  const h = req.headers.get('authorization') ?? '';
  if (h.startsWith('Bearer ')) return h.slice(7).trim();
  const m = (req.headers.get('cookie') ?? '').match(new RegExp(`(?:^|;\\s*)${COOKIE}=([^;]+)`));
  return m ? m[1] : null;
}

// The signed-in user for a cookie (web) or Bearer token (device), or null.
export async function currentUser(req) {
  const token = tokenOf(req);
  if (!token) return null;
  const row = await one(
    `select u.id, u.username, u.display_name, u.title, u.role, s.kind as session_kind, s.token_hash
       from sessions s join users u on u.id = s.user_id
      where s.token_hash = $1 and not s.revoked and s.expires_at > now()`, [sha256(token)]);
  if (row) await q('update sessions set last_used = now() where token_hash = $1', [row.token_hash]);
  return row;
}

export async function requireUser(req) {
  const u = await currentUser(req);
  if (!u) throw new HttpError(401, 'sign in first');
  return u;
}

export const PERSONAS = { it_admin: ['it', 'portfolio', 'project'], pm: ['portfolio', 'project'], lead: ['project'], developer: [] };
export const publicUser = (u) => ({ username: u.username, display_name: u.display_name, title: u.title, role: u.role, personas: PERSONAS[u.role] });
