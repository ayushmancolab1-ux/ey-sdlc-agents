import { R, launchpad, toolkit, type Skill } from './data';

// Domains on the home page: each opens a page with its agents (launchpad) or skills (toolkit kit).
export interface Domain { hidden?: boolean; id: string; num?: string; title: string; sub: string; icon: string; href: string; skills: Skill[] }

const byOrder = (a: any, b: any) => a.order - b.order;
// Every phase in catalog.yaml order, each opening a page of its agents.
const PHASE_ICON: Record<string, string> = {
  '00-orchestration': 'route', '06-planning-estimation': 'kanban', '01-discovery-design': 'drafting-compass',
  '02-code-development': 'code', '03-review-optimization': 'search-code', '04-testing-security': 'shield-check',
  '05-release': 'rocket', '07-operations': 'activity',
};

export const agentDomains: Domain[] = R.phases.map((p) => ({
  id: p.id, title: p.title, sub: p.outcome, icon: PHASE_ICON[p.id] ?? 'circle', href: `domains/${p.id}`,
  skills: launchpad.filter((s) => s.phase === p.id).sort(byOrder),
})).filter((d) => d.skills.length);

export const kitDomains: Domain[] = R.kits
  .map((k) => ({ id: k.id, title: k.title, sub: k.explainer, icon: k.icon, href: `toolkits/${k.id}`, skills: toolkit.filter((s) => s.kit === k.id).sort(byOrder) }))
  .filter((d) => d.skills.length);

export const domainOf = (skill: Skill) => (skill.catalog === 'toolkit' ? kitDomains : agentDomains).find((d) => d.skills.includes(skill));
