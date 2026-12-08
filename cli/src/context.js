import { spawnSync } from 'node:child_process';
import os from 'node:os';
import path from 'node:path';
import { list, UsageError } from './args.js';
import { ask, interactive } from './prompt.js';

// "~/x" -> $HOME/x (os.homedir() honours HOME / USERPROFILE); relative -> project root.
export function expandDir(dir, cwd) {
  if (dir === '~' || dir.startsWith('~/')) return path.join(os.homedir(), ...dir.slice(2).split('/').filter(Boolean));
  return path.join(cwd, ...dir.split('/'));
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
