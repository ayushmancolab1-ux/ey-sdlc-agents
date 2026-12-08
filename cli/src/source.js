import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PACKAGE_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');

// Where skills come from. Default: this package's own copy (npx already fetched the repo at the
// requested ref). --ref: a sparse, shallow git clone into ~/.cache/ey-agents/<ref> using the user's
// own git credentials (so private repos work). EY_AGENTS_SOURCE overrides both (local dev, tests).
export function resolveSource({ ref } = {}) {
  if (process.env.EY_AGENTS_SOURCE) return load(path.resolve(process.env.EY_AGENTS_SOURCE));
  if (!ref) return load(PACKAGE_ROOT);
  const local = load(PACKAGE_ROOT);
  const repo = local.catalog.repo.github;
  const cacheRoot = process.env.EY_AGENTS_CACHE || path.join(os.homedir(), '.cache', 'ey-agents');
  const dest = path.join(cacheRoot, ref.replace(/[^A-Za-z0-9._-]/g, '_'));
  const git = (args, cwd) => {
    const r = spawnSync('git', args, { cwd, encoding: 'utf8', timeout: 300_000 });
    if (r.error) throw new Error(`git is required for --ref (${r.error.message})`);
    if (r.status !== 0) throw new Error(`git ${args[0]} failed: ${r.stderr.trim()}`);
  };
  if (fs.existsSync(path.join(dest, '.git'))) {
    git(['fetch', '--depth', '1', 'origin', ref], dest);
    git(['checkout', '-q', 'FETCH_HEAD'], dest);
  } else {
    fs.mkdirSync(cacheRoot, { recursive: true });
    git(['clone', '--depth', '1', '--branch', ref, '--filter=blob:none', '--sparse', `https://github.com/${repo}.git`, dest]);
    git(['sparse-checkout', 'set', 'skills', 'cli'], dest);
  }
  return load(dest);
}

function load(root) {
  const catalogPath = path.join(root, 'cli', 'catalog.json');
  if (!fs.existsSync(catalogPath)) throw new Error(`no cli/catalog.json in ${root}; run \`npm run build\` in the source repo`);
  return { root, skillsDir: path.join(root, 'skills'), catalog: JSON.parse(fs.readFileSync(catalogPath, 'utf8')) };
}
