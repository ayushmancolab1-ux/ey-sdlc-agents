import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { UsageError } from './args.js';

export const home = () => path.join(os.homedir(), '.ey-agents');
export const credsPath = () => path.join(home(), 'credentials.json');
export const apiBase = (catalog) => (process.env.EY_AGENTS_API || catalog.repo.site_url || 'https://ey-sdlc-agents.vercel.app').replace(/\/$/, '');

export function readCreds() {
  try {
    const c = JSON.parse(fs.readFileSync(credsPath(), 'utf8'));
    return c?.token && c?.api ? c : null;
  } catch {
    return null;
  }
}

export function writeCreds(c) {
  fs.mkdirSync(home(), { recursive: true });
  fs.writeFileSync(credsPath(), `${JSON.stringify(c, null, 2)}\n`, { mode: 0o600 });
  fs.chmodSync(credsPath(), 0o600); // the file may already exist with looser permissions
}

// Installs are attributed to a signed-in person. EY_AGENTS_REQUIRE_LOGIN=0 turns this off (tests, offline CI).
export function requireLogin(ctx) {
  if (process.env.EY_AGENTS_REQUIRE_LOGIN === '0') return readCreds();
  const c = readCreds();
  if (!c) throw new UsageError(`sign in first: npx github:${ctx.source.catalog.repo.github} login`);
  return c;
}

export function orgProject(cwd) {
  try {
    return fs.readFileSync(path.join(cwd, '.ey-agents', 'profile.yaml'), 'utf8').match(/^org_project:\s*"?([A-Za-z0-9_-]+)"?/m)?.[1] ?? null;
  } catch {
    return null;
  }
}

export async function api(creds, method, route, payload) {
  const r = await fetch(`${creds.api}${route}`, {
    method,
    headers: { 'content-type': 'application/json', ...(creds.token ? { authorization: `Bearer ${creds.token}` } : {}) },
    body: payload === undefined ? undefined : JSON.stringify(payload),
    signal: AbortSignal.timeout(10_000),
  });
  const data = await r.json().catch(() => ({}));
  return { status: r.status, data };
}

// Usage events never fail an install: a warning at most.
export async function sendEvents(ctx, creds, events) {
  if (!creds || !events.length) return;
  try {
    const { status } = await api(creds, 'POST', '/api/events', { events });
    if (status === 401) ctx.log.warn('your sign-in has expired or was revoked: run login again to keep reporting usage');
  } catch {
    ctx.log.warn('could not reach the usage service; the install worked');
  }
}
