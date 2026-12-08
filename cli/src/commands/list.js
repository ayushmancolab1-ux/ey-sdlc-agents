import { lockPath, readLock } from '../lockfile.js';
import { groupLabel } from '../registry.js';

export async function listCmd(ctx) {
  const { flags, source, log } = ctx;
  const lock = readLock(lockPath(ctx.cwd, flags.global), { catalog: source.catalog, global: Boolean(flags.global) });
  const skills = source.catalog.skills.filter(
    (s) =>
      (!flags.catalog || s.catalog === flags.catalog) &&
      (!flags.phase || (s.phase ?? '').startsWith(String(flags.phase))) &&
      (!flags.kit || s.kit === flags.kit)
  );
  if (flags.json) {
    log.out(JSON.stringify(skills.map(({ name, display, catalog, phase, kit, version }) => ({ name, display, catalog, phase, kit, version, installed: Boolean(lock.skills[name]) })), null, 2));
    return 0;
  }
  let group = null;
  for (const s of skills) {
    const g = `${s.catalog === 'toolkit' ? 'Toolkit' : 'Launchpad'} · ${groupLabel(source.catalog, s)}`;
    if (g !== group) log.out(`\n${(group = g)}`);
    const mark = lock.skills[s.name] ? '✓' : ' ';
    log.out(`  ${mark} ${s.name.padEnd(30)} ${s.display}`);
  }
  log.out(`\nBundles: ${source.catalog.bundles.map((b) => `bundle:${b.id}`).join(', ')}`);
  return 0;
}
