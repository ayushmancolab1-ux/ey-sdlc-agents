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

// Device code sign-in: the password is typed only on the website, never in the terminal.
export async function login(ctx) {
  const { flags, source, log } = ctx;
  const base = apiBase(source.catalog);
  const label = String(flags.label ?? `${os.platform() === 'darwin' ? 'Mac' : os.platform() === 'win32' ? 'Windows PC' : 'Linux PC'}`);
  const start = await api({ api: base }, 'POST', '/api/device?action=start', { label });
  if (start.status !== 200) throw new Error(`could not start sign-in at ${base} (${start.status} ${start.data.error ?? ''})`);
  const { device_code, user_code, verification_uri, interval = 3, expires_in = 600 } = start.data;
  log.out(`\nTo link this laptop, open:\n  ${verification_uri}\nand confirm the code  ${user_code}\n`);
  if (!flags['no-browser'] && !process.env.EY_AGENTS_NO_BROWSER) openBrowser(verification_uri);
  const until = Date.now() + expires_in * 1000;
  let user = null;
  let token = null;
  while (Date.now() < until) {
    await sleep(interval * 1000);
    const r = await api({ api: base }, 'POST', '/api/device?action=poll', { device_code });
    if (r.status === 200 && r.data.status === 'approved') {
      ({ token, user } = r.data);
      break;
    }
    if (r.status !== 200) throw new UsageError(r.data.error ?? `sign-in failed (${r.status})`);
  }
  if (!token) throw new UsageError('the code expired before it was confirmed; run login again');
  writeCreds({ api: base, token, user });
  fs.copyFileSync(REPORT_SRC, path.join(home(), 'report.mjs'));
  log.ok(`signed in as ${user.display_name} (${user.username}); token saved to ${credsPath()}`);

  if (flags['no-hooks']) {
    log.info('usage hooks skipped (--no-hooks); agents report usage through their SKILL.md step');
    return 0;
  }
  const want = await confirm(flags, 'Add usage hooks to Claude Code, GitHub Copilot and Antigravity (only those installed)?', true);
  if (!want) return 0;
  try {
    const done = installHooks(path.join(home(), 'report.mjs'));
    done.forEach((t) => log.ok(`~ ${t.file} (usage hook for ${t.tool})`));
    if (!done.length) log.info('no Claude Code, Copilot or Antigravity config folder found; nothing to hook');
    if (done.some((t) => t.tool === 'claude-code')) log.info('Claude Code may ask you to review the new hook once (/hooks)');
  } catch (e) {
    log.warn(e.message);
  }
  return 0;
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
