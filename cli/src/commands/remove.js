import path from 'node:path';
import { UsageError } from '../args.js';
import { exists, removeDir, treeSha } from '../fsutil.js';
import { lockPath, readLock, recordRemove, writeLock } from '../lockfile.js';
import { confirm } from '../prompt.js';
import { plan } from '../targets.js';
import { skillDest } from '../context.js';

export async function remove(ctx) {
  const { flags, names, source, log } = ctx;
  if (!names.length) throw new UsageError('remove: name at least one installed skill');
  const lockFile = lockPath(ctx.cwd, flags.global);
  const lock = readLock(lockFile, { catalog: source.catalog, global: Boolean(flags.global), onDrop: log.warn });
  const toolDirs = flags.tool
    ? plan(source.catalog, String(flags.tool).split(','), { global: Boolean(flags.global), layout: flags.layout ?? 'dedupe' }).dirs.map((d) => d.dir)
    : null;
  let removed = 0;
  let kept = 0;
  for (const name of names) {
    if (!/^[a-z0-9][a-z0-9-]{0,63}$/.test(name)) throw new UsageError(`'${name}' is not a skill name`);
    const entry = lock.skills[name];
    const dirs = toolDirs ?? entry?.installs.map((i) => i.dir) ?? [];
    if (!dirs.length) log.warn(`${name} is not in ${path.basename(lockFile)}; pass --tool to remove it from a tool's folder`);
    for (const dir of dirs) {
      const dest = skillDest(dir, name, ctx.cwd, Boolean(flags.global));
      if (!exists(dest)) {
        recordRemove(lock, name, dir);
        continue;
      }
      if (entry && treeSha(dest) !== entry.sha256 && !flags.force &&
          !(await confirm(flags, `${dir}/${name} has local changes. Delete anyway?`, false))) {
        log.warn(`kept ${dir}/${name} (local changes; use --force)`);
        kept++;
        continue;
      }
      removeDir(dest);
      recordRemove(lock, name, dir);
      removed++;
      log.ok(`- ${dir}/${name}`);
    }
  }
  writeLock(lockFile, lock);
  log.info(`${removed} removed, ${kept} kept`);
  return kept ? 1 : 0;
}
