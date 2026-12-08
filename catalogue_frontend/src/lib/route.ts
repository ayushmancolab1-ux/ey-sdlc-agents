import { R, u, type Skill } from './data';
import { domainOf } from './groups';

// Breadcrumb context shared by the agent overview and per-tool pages.
export function crumbs(skill: Skill) {
  const isKit = skill.catalog === 'toolkit';
  const d = domainOf(skill)!;
  return {
    group: d.num ? `${d.num} ${d.title}` : d.title,
    groupHref: u(d.href),
    root: isKit ? R.brand.toolkits_name : R.brand.product,
    rootHref: u(isKit ? '#toolkits-h' : '#launchpad-h'),
  };
}
