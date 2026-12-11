import { fail, start } from './shell';
import { ago, badge, bars, change, collapse, feedList, getJson, h, heatmap, kpi, n, panel, table, trendChart } from './ui';

void (async () => {
  const ctx = await start('it');
  if (ctx) {
    const { status, data: d } = await getJson('api/stats?view=it');
    if (status !== 200) fail(ctx.body, status, d.error);
    else {
      const k = d.kpi;
      const kpis = h('div', 'kpis six');
      kpis.append(
        kpi('Active users', n(k.active7), `this week · ${n(k.active30)} in 30 days`),
        kpi('Agent invocations', n(k.invokes30), 'last 30 days', change(k.invokes30, k.invokes_prev30)),
        kpi('Installs', n(k.installs30), `${n(k.downloads30)} site downloads, 30 days`),
        kpi('Laptops linked', n(k.laptops), `${n(k.users)} people in the org`),
        kpi('Active projects', `${k.active_projects} of ${k.projects}`, 'used an agent in 30 days'),
        kpi('Agents in use', `${k.agents_used} of ${k.agents_total}`, 'invoked in 30 days'),
      );
      const top = h('div', 'grid-2 wide-left');
      const funnel = bars([
        { label: 'Downloaded', value: d.funnel.downloaded, note: `${n(d.funnel.downloaded)} people` },
        { label: 'Installed', value: d.funnel.installed, note: `${n(d.funnel.installed)} people` },
        { label: 'Used an agent', value: d.funnel.invoked, note: `${n(d.funnel.invoked)} people` },
      ]);
      const tools = bars(d.tools.map((t: any) => ({ label: ctx.tools[t.tool] ?? t.tool, value: t.invoke, note: `${n(t.invoke)} uses · ${n(t.users)} people` })));
      top.append(
        panel('Agent usage, last 90 days', trendChart(d.trend, [{ key: 'invoke', label: 'Invocations', cls: 'inv' }, { key: 'install', label: 'Installs', cls: 'ins' }])),
        panel('Adoption, last 90 days', funnel, h('h3', 'sub-h', 'By coding assistant, 30 days'), tools),
      );
      const heat = panel('Usage by SDLC domain, last 12 weeks',
        heatmap(d.heatmap.weeks, d.heatmap.rows.map((r: any) => ({ label: r.domain, values: r.values })),
          (w) => new Date(`${w}T00:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' }), 'Uses per week'));
      const week = Date.now() - 7 * 864e5;
      const rows = d.agents.map((a: any) => [a.display, a.domain, a.invokes, a.users, a.projects, a.installs,
        a.outdated ? badge(`${a.outdated} behind`, 'warn') : '–', ago(a.last_used),
        !a.installs ? badge('Not installed', 'none') : !a.invokes ? badge('Installed, unused', 'warn') : Date.parse(a.last_used) >= week ? badge('Active', 'ok') : badge('Quiet', 'none')]);
      const leaderboard = panel('Agent leaderboard, last 30 days', collapse(
        table([{ label: 'Agent' }, { label: 'Domain' }, { label: 'Uses (30d)', num: true }, { label: 'People', num: true }, { label: 'Projects', num: true },
          { label: 'Installs', num: true }, { label: 'Old versions' }, { label: 'Last used' }, { label: 'Status' }], rows), 15, 'agents'));
      const unused = d.agents.filter((a: any) => !a.invokes);
      const chips = h('ul', 'chips');
      unused.forEach((a: any) => chips.append(h('li', undefined, a.display)));
      const bottom = h('div', 'grid-2');
      bottom.append(panel(`Agents nobody used in 30 days (${unused.length})`, unused.length ? chips : h('p', 'empty-note', 'Every agent was used.')), panel('Recent activity', feedList(d.feed.slice(0, 12), ctx.tools)));
      ctx.body.replaceChildren(kpis, top, heat, leaderboard, bottom);
    }
  }
})();
