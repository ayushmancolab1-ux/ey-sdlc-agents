import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { inflateRawSync } from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { treeSha } from '../../cli/src/fsutil.js';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
export const BIN = path.join(ROOT, 'cli', 'bin', 'ey-agents.js');
export const REAL_CATALOG = JSON.parse(fs.readFileSync(path.join(ROOT, 'cli', 'catalog.json'), 'utf8'));

export function tmp(prefix = 'ey-cli-') {
  return fs.mkdtempSync(path.join(os.tmpdir(), prefix));
}

function write(file, text) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text);
}

// A fake source repo: real tool map and templates, two small skills and one bundle.
export function makeSource() {
  const src = tmp('ey-src-');
  write(path.join(src, 'skills/ey-alpha/SKILL.md'), '---\nname: ey-alpha\n---\n# Alpha\n');
  write(path.join(src, 'skills/ey-alpha/references/a.md'), 'ref\n');
  write(path.join(src, 'skills/ey-tool/SKILL.md'), '---\nname: ey-tool\n---\n# Tool\n');
  write(path.join(src, 'skills/ey-tool/scripts/run.py'), 'print("hi")\n');
  write(path.join(src, 'skills/ey-tool/scripts/_ey_common.py'), '# vendored\n');
  const skill = (name, catalog, extra) => ({ name, display: name.toUpperCase(), card: 'c', catalog, order: 1, icon: 'x', version: '1.0.0', description: 'd', requires: '', files: [], size: 0, sha256: treeSha(path.join(src, 'skills', name)), ...extra });
  const catalog = {
    ...REAL_CATALOG,
    skills: [skill('ey-alpha', 'launchpad', { phase: '03-review-optimization' }), skill('ey-tool', 'toolkit', { kit: 'code-quality' })],
    bundles: [{ id: 'both', title: 'Both', description: 'd', skills: ['ey-alpha', 'ey-tool'], suggests: [] }],
  };
  write(path.join(src, 'cli/catalog.json'), JSON.stringify(catalog, null, 2));
  return src;
}

export function bumpSource(src, name, file, text) {
  write(path.join(src, 'skills', name, file), text);
  const cat = JSON.parse(fs.readFileSync(path.join(src, 'cli/catalog.json'), 'utf8'));
  const s = cat.skills.find((x) => x.name === name);
  s.sha256 = treeSha(path.join(src, 'skills', name));
  s.version = '1.1.0';
  fs.writeFileSync(path.join(src, 'cli/catalog.json'), JSON.stringify(cat, null, 2));
}

export function makeProject() {
  const dir = tmp('ey-proj-');
  spawnSync('git', ['init', '-q'], { cwd: dir });
  return dir;
}

export function run(args, { cwd, home, src, env = {} }) {
  const r = spawnSync(process.execPath, [BIN, ...args], {
    cwd,
    encoding: 'utf8',
    env: { ...process.env, HOME: home, USERPROFILE: home, EY_AGENTS_REQUIRE_LOGIN: '0', ...(src ? { EY_AGENTS_SOURCE: src } : {}), ...env },
    timeout: 60_000,
  });
  return { code: r.status, out: r.stdout, err: r.stderr };
}

// Skill folder names directly under <root>/<dir>, or [] if the folder is absent.
export function installed(root, dir) {
  const p = path.join(root, ...dir.split('/'));
  return fs.existsSync(p) ? fs.readdirSync(p).sort() : [];
}

// Read a zip's entries (name, data, unix mode) with no dependencies.
export function readZip(file) {
  const buf = fs.readFileSync(file);
  const eocd = buf.lastIndexOf(Buffer.from([0x50, 0x4b, 0x05, 0x06]));
  const count = buf.readUInt16LE(eocd + 10);
  let p = buf.readUInt32LE(eocd + 16);
  const out = [];
  for (let i = 0; i < count; i++) {
    const nameLen = buf.readUInt16LE(p + 28);
    const extraLen = buf.readUInt16LE(p + 30);
    const commentLen = buf.readUInt16LE(p + 32);
    const mode = buf.readUInt32LE(p + 38) >>> 16;
    const local = buf.readUInt32LE(p + 42);
    const csize = buf.readUInt32LE(p + 20);
    const method = buf.readUInt16LE(p + 10);
    const name = buf.toString('utf8', p + 46, p + 46 + nameLen);
    const dataStart = local + 30 + buf.readUInt16LE(local + 26) + buf.readUInt16LE(local + 28);
    const raw = buf.subarray(dataStart, dataStart + csize);
    out.push({ name, mode, data: method === 8 ? inflateRawSync(raw) : raw });
    p += 46 + nameLen + extraLen + commentLen;
  }
  return out;
}
