import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { list, UsageError } from './args.js';
import { ask, interactive } from './prompt.js';

// "~/x" -> $HOME/x (os.homedir() honours HOME / USERPROFILE); relative -> project root.
export function expandDir(dir, cwd) {
  if (dir === '~' || dir.startsWith('~/')) return path.join(os.homedir(), ...dir.slice(2).split('/').filter(Boolean));
  return path.join(cwd, ...dir.split('/'));
}

// <dir>/<name> for a write or delete. In project scope every existing segment below the project root
// must be a real directory, not a symlink: a cloned repo could otherwise point .claude/skills elsewhere.
// Global scope allows symlinks (dotfile managers often link ~/.claude) because home is not repo-controlled.
export function skillDest(dir, name, cwd, global = false) {
  const dest = path.join(expandDir(dir, cwd), name);
  if (global) return dest;
  const rel = path.relative(cwd, dest);
  if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) throw new Error(`${dest} is outside the project`);
  let cur = cwd;
  for (const seg of rel.split(path.sep)) {
    cur = path.join(cur, seg);
    let st;
    try {
      st = fs.lstatSync(cur);
    } catch {
      break; // not created yet
    }
    if (st.isSymbolicLink()) throw new Error(`${path.relative(cwd, cur)} is a symlink; refusing to write through it`);
  }
  return dest;
}

export async function selectTools(ctx) {
  const ids = list(ctx.flags.tool);
  if (ids.length) return ids;
  if (!interactive(ctx.flags)) throw new UsageError(`--tool is required (one or more of: ${ctx.source.catalog.tools.map((t) => t.id).join(', ')})`);
  const menu = ctx.source.catalog.tools.map((t, i) => `  ${i + 1}) ${t.label} [${t.id}]`).join('\n');
  const a = await ask(ctx.flags, `Which coding agent(s)?\n${menu}\nNumbers or ids, comma-separated:`, '1');
  return list(a).map((x) => (/^\d+$/.test(x) ? ctx.source.catalog.tools[Number(x) - 1]?.id : x)).filter(Boolean);
}

// First Python >= 3.10 on PATH, as [cmd, ...args], or null.
export function findPython() {
  for (const cand of [['python3'], ['py', '-3'], ['python']]) {
    const r = spawnSync(cand[0], [...cand.slice(1), '-c', 'import sys; print("%d.%d" % sys.version_info[:2]); sys.exit(sys.version_info < (3, 10))'], { encoding: 'utf8', timeout: 20_000 });
    if (!r.error && r.status === 0) return { cmd: cand, version: r.stdout.trim() };
  }
  return null;
}

export function makeLogger(quiet = false) {
  const w = (stream, prefix) => (msg) => !quiet && stream.write(`${prefix}${msg}\n`);
  return { out: (m) => process.stdout.write(`${m}\n`), info: w(process.stdout, ''), ok: w(process.stdout, ''), warn: w(process.stderr, 'warning: '), error: (m) => process.stderr.write(`error: ${m}\n`) };
}
