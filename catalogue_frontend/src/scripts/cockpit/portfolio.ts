import { fail, start } from './shell';
import { ago, badge, base, change, getJson, h, heatmap, kpi, n, panel, pct, sparkline, table, trendChart } from './ui';

void (async () => {
  const ctx = await start('portfolio');
  if (ctx) {
    const { status, data: d } = await getJson('api/stats?view=portfolio');
    if (status !== 200) fail(ctx.body, status, d.error);
    else if (!d.projects.length) fail(ctx.body, 200, 'You do not manage any projects yet.');
    else {
      const k = d.kpi;
      const kpis = h('div', 'kpis');
      kpis.append(
        kpi('Projects', n(k.projects), 'in your portfolio'),
        kpi('People', n(k.members), 'project members'),
        kpi('Using agents', `${n(k.active)} of ${n(k.members)}`, `${pct(k.members ? k.active / k.members : 0)} adoption, 30 days`),
        kpi('Agent invocations', n(k.invokes30), 'last 30 days', change(k.invokes30, k.invokes_prev30)),
        kpi('Agents in use', n(k.agents), 'across your projects'),
      );
      const cards = h('div', 'project-cards');
      for (const p of d.projects) {
        const a = h('a', 'project-card');
        a.setAttribute('href', `${base()}dashboard/project/?code=${encodeURIComponent(p.code)}`);
        const health = p.adoption >= 0.6 ? badge('Healthy', 'ok') : p.adoption >= 0.3 ? badge('Watch', 'warn') : badge('At risk', 'bad');
        const head = h('div', 'pc-head');
        head.append(h('span', 'pc-code', p.code), health);
        const adoption = h('div', 'bar-track');
        const fill = h('span'); fill.style.width = pct(p.adoption); adoption.append(fill);
        const stats = h('dl', 'pc-stats');
        const dd = (label: string, value: string) => { stats.append(h('dt', undefined, label), h('dd', undefined, value)); };
        const delta = change(p.invokes, p.invokes_prev);
        dd('Uses, 30 days', `${n(p.invokes)} (${delta >= 0 ? '+' : ''}${Math.round(delta * 100)}%)`);
        dd('Agents', n(p.agents));
        dd('Top agent', p.top_agent ?? 'none yet');
        dd('Last activity', ago(p.last_activity));
        a.append(head, h('h3', undefined, p.name), h('p', 'pc-lead', `Lead: ${p.lead ?? 'unassigned'}`),
          h('p', 'pc-adopt', `${p.active} of ${p.members} people using agents`), adoption, sparkline(p.spark), stats);
        cards.append(a);
      }
      const heat = panel('SDLC coverage by project, last 30 days',
        heatmap(d.domains, d.projects.map((p: any) => ({ label: `${p.code} · ${p.name}`, values: d.domains.map((dm: string) => p.coverage[dm] ?? 0) })), (c) => c, 'Uses in 30 days'));
      const row = h('div', 'grid-2 wide-left');
      row.append(
        panel('Portfolio usage, last 30 days', trendChart(d.trend, [{ key: 'invoke', label: 'Invocations', cls: 'inv' }, { key: 'install', label: 'Installs', cls: 'ins' }])),
        panel('Most active people', table([{ label: 'Person' }, { label: 'Projects' }, { label: 'Uses', num: true }, { label: 'Agents', num: true }],
          d.people.slice(0, 8).map((p: any) => [p.name, p.projects, p.invokes, p.agents]))),
      );
      const compare = panel('Project comparison', table(
        [{ label: 'Project' }, { label: 'PM' }, { label: 'Lead' }, { label: 'People', num: true }, { label: 'Adoption', num: true }, { label: 'Uses (30d)', num: true }, { label: 'Previous 30d', num: true }, { label: 'Agents', num: true }, { label: 'Domains', num: true }],
        d.projects.map((p: any) => [`${p.code} · ${p.name}`, p.pm, p.lead, p.members, pct(p.adoption), p.invokes, p.invokes_prev, p.agents, Object.keys(p.coverage).length])));
      ctx.body.replaceChildren(kpis, h('h2', 'sr-only', 'Projects'), cards, heat, row, compare);
    }
  }
})();
