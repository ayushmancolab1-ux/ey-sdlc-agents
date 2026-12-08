import { UsageError } from './args.js';

// Expand names and `bundle:<id>` into skill records, in catalog order, without duplicates.
export function resolveSkills(catalog, names) {
  const byName = new Map(catalog.skills.map((s) => [s.name, s]));
  const wanted = new Set();
  for (const n of names) {
    if (n.startsWith('bundle:')) {
      const b = catalog.bundles.find((x) => x.id === n.slice(7));
      if (!b) throw new UsageError(`unknown bundle '${n.slice(7)}' (bundles: ${catalog.bundles.map((x) => x.id).join(', ')})`);
      b.skills.forEach((s) => wanted.add(s));
    } else if (byName.has(n)) wanted.add(n);
    else if (byName.has(`${catalog.prefix}${n}`)) wanted.add(`${catalog.prefix}${n}`);
    else {
      const near = [...byName.keys()].filter((k) => k.includes(n.replace(/^ey-/, ''))).slice(0, 3);
      throw new UsageError(`unknown skill '${n}'${near.length ? ` (did you mean ${near.join(', ')}?)` : ''}`);
    }
  }
  return catalog.skills.filter((s) => wanted.has(s.name));
}

export function groupLabel(catalog, s) {
  if (s.phase) return catalog.phases.find((p) => p.id === s.phase)?.title ?? s.phase;
  return catalog.kits.find((k) => k.id === s.kit)?.title ?? s.kit;
}
