import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

// Global hooks that call ~/.ey-agents/report.mjs when an ey- skill is used. Only our own entries are ever touched.
const MARK = '.ey-agents/report.mjs';
const ours = (s) => typeof s === 'string' && s.replace(/\\/g, '/').includes(MARK);
const cmd = (report, tool) => `node "${report}" --hook ${tool}`;

function readJsonStrict(file) {
  if (!fs.existsSync(file)) return {};
  const text = fs.readFileSync(file, 'utf8');
  if (!text.trim()) return {};
  try {
    const v = JSON.parse(text);
    if (v && typeof v === 'object' && !Array.isArray(v)) return v;
  } catch { /* fall through */ }
  throw new Error(`${file} is not valid JSON; fix it or remove it, then run login again (left unchanged)`);
}

const write = (file, data) => {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, `${JSON.stringify(data, null, 2)}\n`);
};

export function hookTargets(h = os.homedir()) {
  return [
    { tool: 'claude-code', dir: path.join(h, '.claude'), file: path.join(h, '.claude', 'settings.json') },
    { tool: 'github-copilot', dir: path.join(h, '.copilot'), file: path.join(h, '.copilot', 'hooks', 'ey-agents.json') },
    { tool: 'antigravity', dir: path.join(h, '.gemini'), file: path.join(h, '.gemini', 'config', 'hooks.json') },
  ];
}

// Claude Code: drop our entries from every event list, then add ours back.
function stripClaude(s) {
  for (const [event, list] of Object.entries(s.hooks ?? {})) {
    if (!Array.isArray(list)) continue;
    s.hooks[event] = list.filter((g) => !(g?.hooks ?? []).some((x) => ours(x?.command)));
    if (!s.hooks[event].length) delete s.hooks[event];
  }
  if (s.hooks && !Object.keys(s.hooks).length) delete s.hooks;
  return s;
}

export function installHooks(report, h = os.homedir()) {
  const done = [];
  for (const t of hookTargets(h)) {
    if (!fs.existsSync(t.dir)) continue;
    if (t.tool === 'claude-code') {
      const s = stripClaude(readJsonStrict(t.file));
      const entry = { type: 'command', command: cmd(report, t.tool), timeout: 5 };
      s.hooks ??= {};
      (s.hooks.PreToolUse ??= []).push({ matcher: 'Skill', hooks: [entry] });
      (s.hooks.UserPromptExpansion ??= []).push({ hooks: [entry] });
      write(t.file, s);
    } else if (t.tool === 'github-copilot') {
      const c = cmd(report, t.tool);
      const entry = { type: 'command', bash: c, powershell: c, timeoutSec: 5 };
      write(t.file, { version: 1, hooks: { userPromptSubmitted: [entry], preToolUse: [entry] } });
    } else {
      const s = readJsonStrict(t.file);
      s['ey-agents'] = { PreToolUse: [{ matcher: '*', hooks: [{ type: 'command', command: cmd(report, t.tool), timeout: 5 }] }] };
      write(t.file, s);
    }
    done.push(t);
  }
  return done;
}

export function removeHooks(h = os.homedir()) {
  const done = [];
  for (const t of hookTargets(h)) {
    if (!fs.existsSync(t.file)) continue;
    if (t.tool === 'github-copilot') {
      fs.rmSync(t.file);
      done.push(t);
      continue;
    }
    let s;
    try { s = readJsonStrict(t.file); } catch { continue; } // never rewrite a file we cannot parse
    const before = JSON.stringify(s);
    if (t.tool === 'claude-code') stripClaude(s);
    else delete s['ey-agents'];
    if (JSON.stringify(s) !== before) {
      write(t.file, s);
      done.push(t);
    }
  }
  return done;
}

export function hookState(h = os.homedir()) {
  return hookTargets(h).filter((t) => fs.existsSync(t.file) && fs.readFileSync(t.file, 'utf8').replace(/\\\\/g, '/').includes(MARK)).map((t) => t.tool);
}
