import path from 'node:path';
import { copyDir, diffDirs, exists, removeDir, treeSha } from '../fsutil.js';
import { lockPath, readLock, recordInstall, writeLock } from '../lockfile.js';
import { confirm } from '../prompt.js';
import { skillDest } from '../context.js';
import { ensureLogin } from './login.js';

export async function update(ctx) {
  const { flags, names, source, log } = ctx;
  await ensureLogin(ctx);
  const lockFile = lockPath(ctx.cwd, flags.global);
  const lock = readLock(lockFile, { catalog: source.catalog, global: Boolean(flags.global), onDrop: log.warn });
  const targets = names.length ? names : Object.keys(lock.skills);
  if (!targets.length) {
    log.info('nothing installed (no entries in lock.json)');
    return 0;
  }
  const byName = new Map(source.catalog.skills.map((s) => [s.name, s]));
  let updated = 0;
  let pending = 0;
  for (const name of targets) {
    const entry = lock.skills[name];
    const s = byName.get(name);
    if (!entry) {
      log.warn(`${name} is not installed`);
      continue;
    }
    if (!s) {
      log.warn(`${name} is no longer in the catalogue`);
      continue;
    }
    if (s.deprecated) log.warn(`${name} is deprecated: ${s.deprecated}`);
    for (const { dir, tools } of entry.installs) {
      const dest = skillDest(dir, name, ctx.cwd, Boolean(flags.global));
      const src = path.join(source.skillsDir, name);
      if (exists(dest) && treeSha(dest) === s.sha256) continue;
      const modified = exists(dest) && treeSha(dest) !== entry.sha256;
      const d = exists(dest) ? diffDirs(dest, src) : { added: [], removed: [], changed: [] };
      log.info(`${dir}/${name}: v${entry.version} → v${s.version} (changed ${d.changed.length}, added ${d.added.length}, removed ${d.removed.length})${modified ? ' [LOCAL CHANGES]' : ''}`);
      const ok = modified
        ? flags.force || (await confirm(flags, `Overwrite local changes in ${dir}/${name}?`, false))
        : flags['dry-run'] ? false : await confirm(flags, `Update ${dir}/${name}?`, true);
      if (!ok) {
        pending++;
        continue;
      }
      removeDir(dest);
      copyDir(src, dest);
      recordInstall(lock, s, dir, tools, ctx.sourceInfo);
      updated++;
      log.ok(`↑ ${dir}/${name} v${s.version}`);
    }
  }
  writeLock(lockFile, lock);
  log.info(`${updated} updated, ${pending} pending`);
  return pending ? 1 : 0;
}
