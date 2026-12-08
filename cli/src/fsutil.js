import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

// Must match tools/_lib.py SKIP_NAMES so tree hashes agree with cli/catalog.json.
const SKIP = new Set(['.gitkeep', '.DS_Store', '__pycache__', '.pytest_cache', '.ruff_cache', '.mypy_cache', 'node_modules', '.venv']);

export const exists = (p) => fs.existsSync(p);

// Relative POSIX paths of every file under dir, sorted (same rules as tools/_lib.py skill_files).
export function listFiles(dir) {
  const out = [];
  const walk = (d, rel) => {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      if (SKIP.has(e.name) || e.name.endsWith('.pyc')) continue;
      const r = rel ? `${rel}/${e.name}` : e.name;
      if (e.isDirectory()) walk(path.join(d, e.name), r);
      else if (e.isFile()) out.push(r);
    }
  };
  if (fs.existsSync(dir)) walk(dir, '');
  return out.sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
}

export const sha256 = (buf) => createHash('sha256').update(buf).digest('hex');

// Same algorithm as tools/build_registry.py tree_sha: sha256 over "<path>\n<sha256(file)>\n".
export function treeSha(dir) {
  const h = createHash('sha256');
  for (const rel of listFiles(dir)) h.update(`${rel}\n${sha256(fs.readFileSync(path.join(dir, rel)))}\n`);
  return h.digest('hex');
}

export function copyDir(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const rel of listFiles(src)) {
    const to = path.join(dest, ...rel.split('/'));
    fs.mkdirSync(path.dirname(to), { recursive: true });
    fs.copyFileSync(path.join(src, ...rel.split('/')), to);
    if (rel.startsWith('scripts/') && rel.endsWith('.py') && !path.basename(rel).startsWith('_')) {
      fs.chmodSync(to, 0o755);
    }
  }
}

export const removeDir = (p) => fs.rmSync(p, { recursive: true, force: true });

export function readJson(p, fallback) {
  try {
    return JSON.parse(fs.readFileSync(p, 'utf8'));
  } catch {
    return fallback;
  }
}

export function writeJson(p, data) {
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, `${JSON.stringify(data, null, 2)}\n`);
}

// Files that differ between two skill folders: { added, removed, changed }.
export function diffDirs(installed, source) {
  const a = new Set(listFiles(installed));
  const b = new Set(listFiles(source));
  const changed = [...a].filter(
    (f) => b.has(f) && sha256(fs.readFileSync(path.join(installed, f))) !== sha256(fs.readFileSync(path.join(source, f)))
  );
  return { added: [...b].filter((f) => !a.has(f)), removed: [...a].filter((f) => !b.has(f)), changed };
}
