#!/usr/bin/env node
// Run a Python 3.10+ interpreter with the given args: .venv first, then python3, py -3, python.
// Lets `npm run build` work on Windows and on machines whose python3 is older than 3.10.
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
const venv = process.platform === 'win32' ? join(root, '.venv', 'Scripts', 'python.exe') : join(root, '.venv', 'bin', 'python');
const candidates = [[venv], ['python3'], ['py', '-3'], ['python']].filter(([c]) => !c.includes('.venv') || existsSync(c));
const ok = ([cmd, ...pre]) =>
  spawnSync(cmd, [...pre, '-c', 'import sys; sys.exit(sys.version_info < (3, 10))']).status === 0;
const py = candidates.find(ok);
if (!py) {
  console.error('ey-sdlc-agents: Python 3.10+ not found (tried .venv, python3, py -3, python).');
  process.exit(3);
}
const [cmd, ...pre] = py;
const r = spawnSync(cmd, [...pre, ...process.argv.slice(2)], { stdio: 'inherit' });
process.exit(r.status ?? 1);
