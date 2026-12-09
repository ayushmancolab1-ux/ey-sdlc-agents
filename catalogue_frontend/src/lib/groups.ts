import { R, byName, launchpad, toolkit, type Skill } from './data';

// Domains on the home page: each opens a page with its agents (launchpad) or skills (toolkit kit).
export interface Domain { hidden?: boolean; id: string; num?: string; title: string; sub: string; icon: string; href: string; skills: Skill[] }

const byOrder = (a: any, b: any) => a.order - b.order;
const phase = (id: string) => R.phases.find((p) => p.id === id)!;
const PHASE_ICON: Record<string, string> = { '02-code-development': 'code', '03-review-optimization': 'search-code', '04-testing-security': 'shield-check' };

export const agentDomains: Domain[] = [
  { hidden: true, id: 'journey', title: 'Delivery Journey', sub: phase('00-orchestration').outcome, icon: 'route', href: 'domains/journey',
    skills: ['ey-sdlc-orchestrator', 'ey-requirements-analyst', 'ey-technical-design', 'ey-solution-architect', 'ey-project-scaffolder', 'ey-release-readiness']
      .filter((n) => byName.has(n)).map((n) => byName.get(n)!) },
  ...Object.keys(PHASE_ICON).map(phase).map((p) => ({
    id: p.id, num: p.id.slice(0, 2), title: p.title, sub: p.outcome, icon: PHASE_ICON[p.id], href: `domains/${p.id}`,
    skills: launchpad.filter((s) => s.phase === p.id).sort(byOrder),
  })),
];

export const kitDomains: Domain[] = R.kits
  .map((k) => ({ id: k.id, title: k.title, sub: k.explainer, icon: k.icon, href: `toolkits/${k.id}`, skills: toolkit.filter((s) => s.kit === k.id).sort(byOrder) }))
  .filter((d) => d.skills.length);

export const domainOf = (skill: Skill) => (skill.catalog === 'toolkit' ? kitDomains : agentDomains).find((d) => d.skills.includes(skill));
