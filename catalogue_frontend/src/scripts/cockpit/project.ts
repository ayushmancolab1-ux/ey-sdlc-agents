import { fail, start } from './shell';
import { $, ago, badge, bars, base, feedList, getJson, h, kpi, n, panel, table, trendChart } from './ui';

void (async () => {
  const ctx = await start('project');
  if (ctx) {
    let code = new URLSearchParams(location.search).get('code');
    const list = await getJson('api/stats?view=project');
    const choices: { code: string; name: string }[] = list.data.choose ?? [];
    if (!code && choices.length) code = choices[0].code;
    if (!code) fail(ctx.body, 200, 'You do not lead any projects yet.');
    else {
      const picker = $('project-picker') as HTMLSelectElement;
      picker.replaceChildren(...choices.map((c) => { const o = h('option', undefined, `${c.code} · ${c.name}`) as HTMLOptionElement; o.value = c.code; o.selected = c.code === code; return o; }));
      picker.closest('label')!.hidden = choices.length < 2;
      picker.addEventListener('change', () => { location.search = `?code=${encodeURIComponent(picker.value)}`; });
      const { status, data: d } = await getJson(`api/stats?view=project&code=${encodeURIComponent(code)}`);
      if (status !== 200) fail(ctx.body, status, d.error);
      else {
        const p = d.project, k = d.kpi;
        const head = h('div', 'project-head');
        head.append(h('p', 'pc-code', p.code), h('h2', undefined, p.name), h('p', 'section-sub', `${p.description ?? ''} PM: ${p.pm ?? 'unassigned'} · Lead: ${p.lead ?? 'unassigned'}`));
        const kpis = h('div', 'kpis');
        kpis.append(
          kpi('Team', n(k.members), `${k.linked} laptops linked`),
          kpi('Active this week', `${k.active7} of ${k.members}`, 'used an agent in 7 days'),
          kpi('Agent invocations', n(k.invokes30), 'last 30 days'),
          kpi('Agents in use', n(k.agents), 'invoked in 30 days'),
          kpi('SDLC coverage', `${k.domains} of ${k.domains_total}`, 'domains with agent use'),
        );
        const row = h('div', 'grid-2 wide-left');
        row.append(
          panel('Project usage, last 30 days', trendChart(d.trend, [{ key: 'invoke', label: 'Invocations', cls: 'inv' }, { key: 'install', label: 'Installs', cls: 'ins' }])),
          panel('Coverage across the SDLC', bars(d.coverage.map((c: any) => ({ label: c.domain, value: c.invokes, note: c.invokes ? `${n(c.invokes)} uses · ${c.agents} agent${c.agents === 1 ? '' : 's'}` : 'not used' })))),
        );
        const team = panel('Team', table(
          [{ label: 'Person' }, { label: 'Role' }, { label: 'Laptop' }, { label: 'Last active' }, { label: 'Uses (30d)', num: true }, { label: 'Top agent' }, { label: 'Coding assistants' }],
          d.team.map((t: any) => [t.name, `${t.role} · ${t.title ?? ''}`, t.linked ? badge('Linked', 'ok') : badge('Not linked', 'warn'), ago(t.last_active), t.invokes, t.top_agent ?? '–',
            (t.tools ?? '').split(', ').filter(Boolean).map((x: string) => ctx.tools[x] ?? x).join(', ') || '–'])));
        const agents = panel('Agents used in this project', table(
          [{ label: 'Agent' }, { label: 'Domain' }, { label: 'Uses (30d)', num: true }, { label: 'People', num: true }, { label: 'Last used' }],
          d.agents.filter((a: any) => a.invokes).map((a: any) => [a.display, a.domain, a.invokes, a.users, ago(a.last_used)])));
        const side = h('div', 'stack');
        const unused = h('ul', 'chips'); d.unused.forEach((a: any) => unused.append(h('li', undefined, a.display)));
        const offline = d.team.filter((t: any) => !t.linked);
        const notLinked = h('ul', 'chips'); offline.forEach((t: any) => notLinked.append(h('li', undefined, t.name)));
        side.append(
          panel('Installed but not used', d.unused.length ? unused : h('p', 'empty-note', 'Every installed agent is in use.')),
          panel('Not onboarded yet', offline.length ? notLinked : h('p', 'empty-note', 'Everyone has linked a laptop.')),
        );
        const row2 = h('div', 'grid-2 wide-left');
        row2.append(agents, side);
        const link = h('a', 'text-link', 'Back to the portfolio');
        link.setAttribute('href', `${base()}dashboard/portfolio/`);
        link.hidden = !ctx.user.personas.includes('portfolio');
        ctx.body.replaceChildren(head, kpis, row, team, row2, panel('Recent activity', feedList(d.feed, ctx.tools)), link);
      }
    }
  }
})();
