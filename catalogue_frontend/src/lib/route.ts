import { R, kitOf, phaseOf, u, type Skill } from './data';

// Breadcrumb context shared by the agent overview and per-tool pages.
export function crumbs(skill: Skill) {
  const isKit = skill.catalog === 'toolkit';
  return {
    group: isKit ? kitOf(skill)!.title : `${skill.phase!.slice(0, 2)} ${phaseOf(skill)!.title}`,
    groupHref: isKit ? u(`toolkits/${skill.kit}`) : u(['00', '01', '05'].includes(skill.phase!.slice(0, 2)) ? '#journey' : `#${skill.phase}`),
    root: isKit ? R.brand.toolkits_name : 'Launchpad',
    rootHref: isKit ? u('#toolkits-h') : u(),
  };
}
