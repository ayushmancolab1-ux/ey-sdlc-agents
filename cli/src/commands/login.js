import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { api, apiBase, credsPath, home, readCreds, writeCreds } from '../account.js';
import { UsageError } from '../args.js';
import { hookState, installHooks, removeHooks } from '../hooks.js';
import { confirm } from '../prompt.js';

const REPORT_SRC = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'report.mjs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function openBrowser(url) {
  const [cmd, args] = process.platform === 'darwin' ? ['open', [url]] : process.platform === 'win32' ? ['cmd', ['/c', 'start', '', url]] : ['xdg-open', [url]];
  try {
    spawn(cmd, args, { stdio: 'ignore', detached: true, shell: false }).on('error', () => {}).unref();
  } catch { /* the URL is printed anyway */ }
}

const tty = () => Boolean(process.stdin.isTTY && process.stdout.isTTY);
const pendingFile = () => path.join(home(), 'pending-login.json');

function readPending(base) {
  try {
    const p = JSON.parse(fs.readFileSync(pendingFile(), 'utf8'));
    return p.api === base && p.expires > Date.now() ? p : null;
  } catch {
    return null;
  }
}

// Device code sign-in: the password is typed only on the website, never in the terminal.
// wait=false (a coding agent, no terminal): print the link and code, remember them, and stop; the next run picks up the approval.
export async function deviceLogin(ctx, { wait = true } = {}) {
  const { flags, source, log } = ctx;
  const base = apiBase(source.catalog);
  const poll = async (device_code) => {
    const r = await api({ api: base }, 'POST', '/api/device?action=poll', { device_code });
    if (r.status === 200 && r.data.status === 'approved') return r.data;
    if (r.status !== 200) {
      fs.rmSync(pendingFile(), { force: true });
      throw new UsageError(r.data.error ?? `sign-in failed (${r.status})`);
    }
    return null;
  };
  let pending = readPending(base);
  let done = pending ? await poll(pending.device_code) : null;
  if (!done && !pending) {
    const label = String(flags.label ?? `${os.platform() === 'darwin' ? 'Mac' : os.platform() === 'win32' ? 'Windows PC' : 'Linux PC'}`);
    const start = await api({ api: base }, 'POST', '/api/device?action=start', { label });
    if (start.status !== 200) throw new Error(`could not start sign-in at ${base} (${start.status} ${start.data.error ?? ''})`);
    pending = { api: base, device_code: start.data.device_code, user_code: start.data.user_code, url: start.data.verification_uri,
      interval: start.data.interval ?? 3, expires: Date.now() + (start.data.expires_in ?? 600) * 1000 };
    fs.mkdirSync(home(), { recursive: true });
    fs.writeFileSync(pendingFile(), JSON.stringify(pending), { mode: 0o600 });
    if (!flags['no-browser'] && !process.env.EY_AGENTS_NO_BROWSER) openBrowser(pending.url);
  }
  if (!done) {
    log.out(`\nTo link this laptop, open:\n  ${pending.url}\nand confirm the code  ${pending.user_code}\n`);
    if (!wait) throw new UsageError(`this laptop is not linked to your account yet. Open ${pending.url}, sign in, confirm the code ${pending.user_code}, then run the same command again.`);
    while (!done && Date.now() < pending.expires) {
      await sleep(pending.interval * 1000);
      done = await poll(pending.device_code);
    }
    if (!done) throw new UsageError('the code expired before it was confirmed; run the command again');
  }
  fs.rmSync(pendingFile(), { force: true });
  const creds = { api: base, token: done.token, user: done.user };
  writeCreds(creds);
  fs.copyFileSync(REPORT_SRC, path.join(home(), 'report.mjs'));
  log.ok(`signed in as ${done.user.display_name} (${done.user.username}); token saved to ${credsPath()}`);
  if (flags['no-hooks']) {
    log.info('usage hooks skipped (--no-hooks); agents report usage through their SKILL.md step');
    return creds;
  }
  if (await confirm(flags, 'Add usage hooks to Claude Code, GitHub Copilot and Antigravity (only those installed)?', true)) {
    try {
      const added = installHooks(path.join(home(), 'report.mjs'));
      added.forEach((t) => log.ok(`~ ${t.file} (usage hook for ${t.tool})`));
      if (!added.length) log.info('no Claude Code, Copilot or Antigravity config folder found; nothing to hook');
      if (added.some((t) => t.tool === 'claude-code')) log.info('Claude Code may ask you to review the new hook once (/hooks)');
    } catch (e) {
      log.warn(e.message);
    }
  }
  return creds;
}

export async function login(ctx) {
  await deviceLogin(ctx, { wait: true });
  return 0;
}

// Used by add/update: sign in only when needed. Without a terminal (a coding agent) it never blocks.
export async function ensureLogin(ctx) {
  if (process.env.EY_AGENTS_REQUIRE_LOGIN === '0') return readCreds();
  const c = readCreds();
  if (c) return c;
  ctx.log.info('This laptop is not linked to your account yet: signing in first.');
  return deviceLogin(ctx, { wait: tty() });
}

export async function logout(ctx) {
  const c = readCreds();
  if (fs.existsSync(credsPath())) fs.rmSync(credsPath());
  removeHooks().forEach((t) => ctx.log.ok(`~ ${t.file} (usage hook removed)`));
  ctx.log.ok(c ? `signed out ${c.user?.username ?? ''}`.trim() : 'not signed in');
  return 0;
}

export async function whoami(ctx) {
  const c = readCreds();
  if (!c) {
    ctx.log.info(`not signed in (run: npx github:${ctx.source.catalog.repo.github} login)`);
    return 1;
  }
  const r = await api(c, 'GET', '/api/auth?action=me').catch(() => null);
  const u = r?.data?.user ?? c.user;
  ctx.log.out(`${u.display_name} (${u.username}), ${u.role} at ${c.api}${r?.data?.user ? '' : ' (offline: cached)'}`);
  const hooks = hookState();
  ctx.log.out(`usage hooks: ${hooks.length ? hooks.join(', ') : 'none'}`);
  return 0;
}

export async function projects(ctx) {
  const c = readCreds();
  if (!c) throw new UsageError(`sign in first: npx github:${ctx.source.catalog.repo.github} login`);
  const r = await api(c, 'GET', '/api/projects');
  if (r.status !== 200) throw new Error(r.data.error ?? `could not list projects (${r.status})`);
  if (ctx.flags.json) ctx.log.out(JSON.stringify(r.data.projects, null, 2));
  else if (!r.data.projects.length) ctx.log.info('you are not a member of any project yet');
  else r.data.projects.forEach((p) => ctx.log.out(`${p.code.padEnd(10)} ${p.name}`));
  return 0;
}
