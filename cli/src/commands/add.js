import path from 'node:path';
import { UsageError } from '../args.js';
import { copyDir, diffDirs, exists, removeDir, treeSha } from '../fsutil.js';
import { lockPath, readLock, recordInstall, writeLock } from '../lockfile.js';
import { confirm } from '../prompt.js';
import { resolveSkills } from '../registry.js';
import { invocation, plan, toolById } from '../targets.js';
import { skillDest, findPython, selectTools } from '../context.js';
import { sendEvents } from '../account.js';
import { ensureLogin } from './login.js';
import { ensureProject } from '../setup.js';

export async function add(ctx) {
  const { flags, names, source, log } = ctx;
  if (!names.length) throw new UsageError('add: name at least one skill or bundle:<id> (see `ey-agents list`)');
  const skills = resolveSkills(source.catalog, names);
  const tools = await selectTools(ctx);
  const layout = flags.layout ?? 'dedupe';
  if (!['dedupe', 'per-tool'].includes(layout)) throw new UsageError('--layout must be dedupe or per-tool');
  const p = plan(source.catalog, tools, { global: Boolean(flags.global), layout });
  p.skipped.forEach((s) => log.warn(`skip ${s.tool}: ${s.reason}`));
  p.notes.forEach((n) => log.info(n));
  if (!p.dirs.length) throw new UsageError('nothing to install for the chosen tools');
  const creds = await ensureLogin(ctx);
  const project = await ensureProject(ctx, creds);

  const lockFile = lockPath(ctx.cwd, flags.global);
  const lock = readLock(lockFile, { catalog: source.catalog, global: Boolean(flags.global), onDrop: log.warn });
  let installed = 0;
  const events = [];
  let kept = 0;
  for (const { dir, tools: ids } of p.dirs) {
    for (const s of skills) {
      const src = path.join(source.skillsDir, s.name);
      if (!exists(src)) throw new Error(`source is missing skills/${s.name}; rebuild the source repo`);
      const dest = skillDest(dir, s.name, ctx.cwd, Boolean(flags.global));
      if (exists(dest)) {
        const current = treeSha(dest);
        if (current === s.sha256) {
          recordInstall(lock, s, dir, ids, ctx.sourceInfo);
          log.info(`= ${dir}/${s.name} is already at v${s.version}`);
          continue;
        }
        const locked = lock.skills[s.name]?.sha256;
        const modified = current !== locked;
        if (modified) {
          const d = diffDirs(dest, src);
          log.warn(`${dir}/${s.name} has local changes (changed: ${d.changed.length}, only local: ${d.removed.length}, new upstream: ${d.added.length})`);
          const ok = flags.force || (await confirm(flags, `Overwrite ${dir}/${s.name} and lose local changes?`, false));
          if (!ok) {
            log.warn(`kept ${dir}/${s.name} (use --force to overwrite)`);
            kept++;
            continue;
          }
        }
        removeDir(dest);
      }
      copyDir(src, dest);
      recordInstall(lock, s, dir, ids, ctx.sourceInfo);
      installed++;
      for (const tool of ids) events.push({ kind: 'install', skill: s.name, version: s.version, tool, project, source: 'cli' });
      log.ok(`+ ${dir}/${s.name} (v${s.version}) for ${ids.map((i) => toolById(source.catalog, i).label).join(', ')}`);
    }
  }
  writeLock(lockFile, lock);
  await sendEvents(ctx, creds, events);
  log.info(`${installed} installed, ${kept} kept. Lock: ${path.relative(ctx.cwd, lockFile) || lockFile}`);
  const first = skills[0];
  for (const id of new Set(p.dirs.flatMap((d) => d.tools))) {
    log.info(`${toolById(source.catalog, id).label}: ${invocation(toolById(source.catalog, id), first.name)}`);
  }
  if (skills.some((s) => s.catalog === 'toolkit') && !findPython()) {
    log.warn('toolkit skills need Python 3.10+ (python3, or py -3 on Windows); none was found on PATH');
  }
  if (!flags.global && !exists(path.join(ctx.cwd, '.ey-agents', 'profile.yaml'))) {
    log.info(`tip: run \`npx github:${source.catalog.repo.github} init\` to create .ey-agents/profile.yaml`);
  }
  return kept ? 1 : 0;
}
