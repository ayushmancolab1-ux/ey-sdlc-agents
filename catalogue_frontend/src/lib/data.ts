import registry from '../data/registry.json';
import brand from '../data/brand.json';
import icons from '../data/icons.json';

export type Skill = (typeof registry.skills)[number] & { phase?: string; kit?: string };
export const R = registry;
export const BRAND = brand as { logo: string | null; icons: Record<string, string | null>; fonts: string[] };
export const ICONS = icons as Record<string, string>;
export const DEFAULT_TOOL = R.tools[0];

const BASE = import.meta.env.BASE_URL.endsWith('/') ? import.meta.env.BASE_URL : `${import.meta.env.BASE_URL}/`;
export const u = (p = '') => `${BASE}${p.replace(/^\//, '')}`;

export const skills = R.skills as Skill[];
export const launchpad = skills.filter((s) => s.catalog === 'launchpad');
export const toolkit = skills.filter((s) => s.catalog === 'toolkit');
export const byName = new Map(skills.map((s) => [s.name, s]));
export const phaseOf = (s: Skill) => R.phases.find((p) => p.id === s.phase);
export const kitOf = (s: Skill) => R.kits.find((k) => k.id === s.kit);
export const groupLabel = (s: Skill) => (s.phase ? phaseOf(s)?.short : kitOf(s)?.title.toUpperCase()) ?? '';
export const invoke = (tool: (typeof R.tools)[number], name: string) =>
  tool.invoke ? tool.invoke.replace('{name}', name) : 'ask naturally';
export const skillZip = (tool: string, name: string) => u(`downloads/skill/${tool}/${name}.zip`);
export const repoUrl = `https://github.com/${R.repo.github}`;
export const npx = `npx github:${R.repo.github}`;
export const searchText = (s: Skill) =>
  [s.name, s.display, s.card, s.description, phaseOf(s)?.title, kitOf(s)?.title].join(' ').toLowerCase();
