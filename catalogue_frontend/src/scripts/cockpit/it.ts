import { fail, range, reload, span, start } from './shell';
import { ago, badge, bars, change, collapse, feedList, getJson, h, heatmap, kpi, n, panel, table, trendChart } from './ui';

void (async () => {
  const ctx = await start('it');
  if (!ctx) return;
  const load = (days: number) => reload(ctx.body, async () => {
    const { status, data: d } = await getJson(`api/stats?view=it&days=${days}`);
    if (status !== 200) return fail(ctx.body, status, d.error);
    const k = d.kpi, when = span(days);
    const kpis = h('div', 'kpis six');
    kpis.append(
      kpi('Active users', n(k.active), `${when} · ${n(k.active7)} this week`),
      kpi('Agent invocations', n(k.invokes), `vs previous ${days} days`, change(k.invokes, k.invokes_prev)),
      kpi('Installs', n(k.installs), `${n(k.downloads)} site downloads`),
      kpi('Laptops linked', n(k.laptops), `${n(k.users)} people in the org`),
      kpi('Active projects', `${k.active_projects} of ${k.projects}`, `used an agent, ${when}`),
      kpi('Agents in use', `${k.agents_used} of ${k.agents_total}`, `invoked, ${when}`),
    );
    const usage = panel(`Agent usage, ${when}`, trendChart(d.trend, [{ key: 'invoke', label: 'Invocations', cls: 'inv' }, { key: 'install', label: 'Installs', cls: 'ins' }]));
    const row = h('div', 'grid-2');
    row.append(
      panel(`Adoption, ${when}`, bars([
        { label: 'Downloaded', value: d.funnel.downloaded, note: `${n(d.funnel.downloaded)} people` },
        { label: 'Installed', value: d.funnel.installed, note: `${n(d.funnel.installed)} people` },
        { label: 'Used an agent', value: d.funnel.invoked, note: `${n(d.funnel.invoked)} people` },
      ])),
      panel(`By coding assistant, ${when}`, bars(d.tools.map((t: any) => ({ label: ctx.tools[t.tool] ?? t.tool, value: t.invoke, note: `${n(t.invoke)} uses · ${n(t.users)} people` })))),
    );
    const heat = panel('Usage by SDLC domain, last 12 weeks',
      heatmap(d.heatmap.weeks, d.heatmap.rows.map((r: any) => ({ label: r.domain, values: r.values })),
        (w) => new Date(`${w}T00:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' }), 'Uses per week'));
    const week = Date.now() - 7 * 864e5;
    const rows = d.agents.map((a: any) => [a.display, a.domain, a.invokes, a.users, a.projects, a.installs,
      a.outdated ? badge(`${a.outdated} behind`, 'warn') : '–', ago(a.last_used),
      !a.installs ? badge('Not installed', 'none') : !a.invokes ? badge('Installed, unused', 'warn') : Date.parse(a.last_used) >= week ? badge('Active', 'ok') : badge('Quiet', 'none')]);
    const leaderboard = panel(`Agent leaderboard, ${when}`, collapse(
      table([{ label: 'Agent' }, { label: 'Domain' }, { label: `Uses (${days}d)`, num: true }, { label: 'People', num: true }, { label: 'Projects', num: true },
        { label: 'Installs', num: true }, { label: 'Old versions' }, { label: 'Last used' }, { label: 'Status' }], rows), 15, 'agents'));
    const unused = d.agents.filter((a: any) => !a.invokes);
    const chips = h('ul', 'chips');
    unused.forEach((a: any) => chips.append(h('li', undefined, a.display)));
    const bottom = h('div', 'grid-2');
    bottom.append(panel(`Agents nobody used, ${when} (${unused.length})`, unused.length ? chips : h('p', 'empty-note', 'Every agent was used.')), panel('Recent activity', feedList(d.feed.slice(0, 12), ctx.tools)));
    ctx.body.replaceChildren(kpis, usage, row, heat, leaderboard, bottom);
  });
  await load(range(load));
})();
