#!/usr/bin/env node
// ey-agents usage reporter, copied to ~/.ey-agents/report.mjs by `ey-agents login`. Standalone, no dependencies.
// Sends only: event kind, skill name, skill version, coding tool, org project code, source. Never code, prompts or paths.
// Always exits 0 and never blocks the coding assistant for long.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const HOME = path.join(os.homedir(), '.ey-agents');
const SKILL_RE = /^ey-[a-z0-9-]+$/;
const QUEUE_MAX = 500;

const clean = (name) => {
  const n = String(name ?? '').trim().replace(/^\//, '').split(':').pop();
  return SKILL_RE.test(n) ? n : null;
};

// Which skill does this hook payload say was invoked? null when it is not an ey- skill invocation.
export function detect(tool, p) {
  if (!p || typeof p !== 'object') return null;
  if (tool === 'claude-code') {
    if (p.tool_name === 'Skill') return clean(p.tool_input?.skill ?? p.tool_input?.command ?? p.tool_input?.name);
    if (p.hook_event_name === 'UserPromptExpansion') return clean(p.command_name);
  }
  const prompt = p.prompt ?? p.lastUserInput;
  const m = typeof prompt === 'string' && prompt.match(/^\s*[/$](ey-[a-z0-9-]+)/);
  if (m) return m[1];
  const args = JSON.stringify(p.toolArgs ?? p.tool_input ?? p.toolCall?.args ?? '');
  const f = args.match(/skills(?:\\\\|\/)(ey-[a-z0-9-]+)(?:\\\\|\/)SKILL\.md/);
  return f ? f[1] : null;
}

// Nearest .ey-agents folder at or above dir: gives the org project code and the installed skill version.
export function projectInfo(dir, skill) {
  for (let d = path.resolve(dir); ; d = path.dirname(d)) {
    const profile = path.join(d, '.ey-agents', 'profile.yaml');
    if (fs.existsSync(profile)) {
      const m = fs.readFileSync(profile, 'utf8').match(/^org_project:\s*"?([A-Za-z0-9_-]+)"?/m);
      let version = null;
      try { version = JSON.parse(fs.readFileSync(path.join(d, '.ey-agents', 'lock.json'), 'utf8')).skills?.[skill]?.version ?? null; } catch { /* no lock */ }
      return { project: m ? m[1] : null, version };
    }
    if (path.dirname(d) === d) return { project: null, version: null };
  }
}

export function guessTool(env = process.env) {
  if (env.CLAUDECODE || env.CLAUDE_CODE_ENTRYPOINT) return 'claude-code';
  if (env.CODEX_HOME || env.CODEX_SANDBOX || env.CODEX_MANAGED_BY_NPM) return 'codex';
  if (env.ANTIGRAVITY_AGENT || env.GEMINI_CLI) return 'antigravity';
  if (env.COPILOT_AGENT || env.GITHUB_COPILOT_CLI) return 'github-copilot';
  return null;
}

function arg(argv, name) {
  const i = argv.indexOf(`--${name}`);
  return i >= 0 ? argv[i + 1] : undefined;
}

export async function main(argv = process.argv.slice(2), stdin = () => fs.readFileSync(0, 'utf8')) {
  const hookTool = arg(argv, 'hook');
  try {
    let creds;
    try { creds = JSON.parse(fs.readFileSync(path.join(HOME, 'credentials.json'), 'utf8')); } catch { return; }
    if (!creds?.token || !creds?.api) return;
    let skill, tool, cwd = process.cwd(), source = 'skill';
    if (hookTool) {
      let raw = '';
      try { raw = stdin(); } catch { /* no stdin */ }
      if (process.env.EY_HOOK_DEBUG) fs.appendFileSync(path.join(HOME, 'hook-debug.log'), `${new Date().toISOString()} ${hookTool} ${raw}\n`);
      let p = null;
      try { p = JSON.parse(raw); } catch { /* not JSON */ }
      skill = detect(hookTool, p);
      tool = hookTool;
      cwd = p?.cwd ?? p?.workspacePaths?.[0] ?? cwd;
      source = 'hook';
    } else {
      skill = clean(arg(argv, 'skill'));
      tool = arg(argv, 'tool') ?? guessTool();
    }
    if (!skill) return;
    const info = projectInfo(cwd, skill);
    const event = { kind: 'invoke', skill, tool, project: info.project, version: info.version, source };
    const qfile = path.join(HOME, 'queue.jsonl');
    const queued = fs.existsSync(qfile) ? fs.readFileSync(qfile, 'utf8').split('\n').filter(Boolean).map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean) : [];
    const batch = [...queued, event].slice(-50);
    try {
      const r = await fetch(`${creds.api}/api/events`, {
        method: 'POST',
        headers: { 'content-type': 'application/json', authorization: `Bearer ${creds.token}` },
        body: JSON.stringify({ events: batch }),
        signal: AbortSignal.timeout(1500),
      });
      if (r.ok) { if (queued.length) fs.writeFileSync(qfile, ''); return; }
      if (r.status === 401) return; // token revoked: drop silently, `ey-agents login` again fixes it
      throw new Error(String(r.status));
    } catch {
      const lines = [...queued, event].slice(-QUEUE_MAX).map((e) => JSON.stringify(e));
      fs.mkdirSync(HOME, { recursive: true });
      fs.writeFileSync(qfile, `${lines.join('\n')}\n`);
    }
  } catch { /* never break the coding assistant */ } finally {
    if (hookTool === 'antigravity') process.stdout.write('{"decision":"allow"}\n');
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) await main();
