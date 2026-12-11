import { requireUser } from './_lib/auth.js';
import { domainOf, launchpadCount, PHASES, SKILLS, skillCount, versionOf } from './_lib/catalog.js';
import { one, q } from './_lib/db.js';
import { handle, HttpError, json, param } from './_lib/http.js';

// Whitelisted day counts only, so interpolating them into SQL is safe.
const RANGES = [7, 30, 90];
const since = (days) => `now() - interval '${days} days'`;
const display = (name) => SKILLS.get(name)?.display ?? name;

// Daily invoke/install/download counts for the last `days`, optionally limited to some projects.
async function trend(days, projectIds = null) {
  return q(
    `select to_char(d, 'YYYY-MM-DD') as d,
            count(e.id) filter (where e.kind = 'invoke')::int as invoke,
            count(e.id) filter (where e.kind = 'install')::int as install,
            count(e.id) filter (where e.kind = 'download')::int as download
       from generate_series(date_trunc('day', now()) - ($1 || ' days')::interval, date_trunc('day', now()), interval '1 day') d
       left join events e on e.ts >= d and e.ts < d + interval '1 day' and ($2::int[] is null or e.project_id = any($2::int[]))
      group by d order by d`, [String(days - 1), projectIds]);
}

async function feed(projectIds = null, limit = 25) {
  const rows = await q(
    `select e.ts, e.kind, e.skill, e.tool, u.display_name as user_name, p.code as project
       from events e left join users u on u.id = e.user_id left join projects p on p.id = e.project_id
      where ($1::int[] is null or e.project_id = any($1::int[])) order by e.ts desc limit $2`, [projectIds, limit]);
  return rows.map((r) => ({ ...r, display: display(r.skill) }));
}

const topBy = (rows, key) => {
  const best = new Map();
  for (const r of rows) if (!best.has(r[key]) || best.get(r[key]).n < r.n) best.set(r[key], r);
  return best;
};

async function itView(days) {
  const S = since(days), P = since(days * 2);
  const kpi = await one(`select
      (select count(distinct user_id)::int from events where kind = 'invoke' and ts > now() - interval '7 days') as active7,
      (select count(distinct user_id)::int from events where kind = 'invoke' and ts > ${S}) as active,
      (select count(*)::int from events where kind = 'invoke' and ts > ${S}) as invokes,
      (select count(*)::int from events where kind = 'invoke' and ts <= ${S} and ts > ${P}) as invokes_prev,
      (select count(*)::int from events where kind = 'install' and ts > ${S}) as installs,
      (select count(*)::int from events where kind = 'download' and ts > ${S}) as downloads,
      (select count(*)::int from sessions where kind = 'device' and not revoked and expires_at > now()) as laptops,
      (select count(distinct project_id)::int from events where kind = 'invoke' and project_id is not null and ts > ${S}) as active_projects,
      (select count(*)::int from projects) as projects,
      (select count(*)::int from users) as users`, []);
  const funnel = await one(`select
      count(distinct user_id) filter (where kind = 'download')::int as downloaded,
      count(distinct user_id) filter (where kind = 'install')::int as installed,
      count(distinct user_id) filter (where kind = 'invoke')::int as invoked
      from events where ts > ${S}`, []);
  const tools = await q(`select tool, count(*) filter (where kind = 'invoke')::int as invoke, count(*) filter (where kind = 'install')::int as install,
      count(distinct user_id)::int as users from events where ts > ${S} and tool is not null group by tool order by invoke desc`, []);
  const agentRows = await q(`select skill,
      count(*) filter (where kind = 'invoke' and ts > ${S})::int as invokes,
      count(distinct user_id) filter (where kind = 'invoke' and ts > ${S})::int as users,
      count(distinct project_id) filter (where kind = 'invoke' and ts > ${S})::int as projects,
      count(*) filter (where kind = 'install')::int as installs,
      max(ts) filter (where kind = 'invoke') as last_used
      from events group by skill`, []);
  const versions = await q(`select distinct on (user_id, skill) skill, skill_version from events
      where skill_version is not null order by user_id, skill, ts desc`, []);
  const outdated = new Map();
  for (const v of versions) if (v.skill_version !== versionOf(v.skill)) outdated.set(v.skill, (outdated.get(v.skill) ?? 0) + 1);
  const byName = new Map(agentRows.map((r) => [r.skill, r]));
  const agents = [...SKILLS.keys()].map((name) => {
    const r = byName.get(name) ?? { invokes: 0, users: 0, projects: 0, installs: 0, last_used: null };
    return { skill: name, display: display(name), domain: domainOf(name), kind: SKILLS.get(name).catalog, ...r, skill: name, outdated: outdated.get(name) ?? 0 };
  }).sort((a, b) => b.invokes - a.invokes || b.installs - a.installs);
  const weekly = await q(`select skill, to_char(date_trunc('week', ts), 'YYYY-MM-DD') as w, count(*)::int as n from events
      where kind = 'invoke' and ts >= date_trunc('week', now()) - interval '11 weeks' group by 1, 2`, []);
  const weeks = [...new Set(weekly.map((r) => r.w))].sort();
  const domains = new Map();
  for (const r of weekly) {
    const d = domainOf(r.skill);
    if (!domains.has(d)) domains.set(d, new Array(weeks.length).fill(0));
    domains.get(d)[weeks.indexOf(r.w)] += r.n;
  }
  return {
    kpi: { ...kpi, agents_used: agents.filter((a) => a.invokes).length, agents_total: skillCount, launchpad_total: launchpadCount },
    trend: await trend(days), funnel, tools, agents,
    heatmap: { weeks, rows: [...domains].map(([domain, values]) => ({ domain, values })).sort((a, b) => b.values.reduce((x, y) => x + y, 0) - a.values.reduce((x, y) => x + y, 0)) },
    feed: await feed(), days,
  };
}

async function projectsFor(u) {
  if (u.role === 'it_admin') return q('select id from projects order by code', []);
  return q('select id from projects where pm_user_id = $1 order by code', [u.id]);
}

async function portfolioView(u, days) {
  const S = since(days), P = since(days * 2);
  const ids = (await projectsFor(u)).map((r) => r.id);
  if (!ids.length) return { projects: [], heatmap: { domains: PHASES, rows: [] }, people: [], kpi: { projects: 0, members: 0, active: 0, invokes: 0, invokes_prev: 0, agents: 0 }, days };
  const projects = await q(`select p.id, p.code, p.name, p.description, l.display_name as lead, pm.display_name as pm,
      (select count(*)::int from memberships m where m.project_id = p.id) as members,
      (select count(distinct user_id)::int from events e where e.project_id = p.id and e.kind = 'invoke' and e.ts > ${S}) as active,
      (select count(*)::int from events e where e.project_id = p.id and e.kind = 'invoke' and e.ts > ${S}) as invokes,
      (select count(*)::int from events e where e.project_id = p.id and e.kind = 'invoke' and e.ts <= ${S} and e.ts > ${P}) as invokes_prev,
      (select count(distinct skill)::int from events e where e.project_id = p.id and e.kind = 'invoke' and e.ts > ${S}) as agents,
      (select max(ts) from events e where e.project_id = p.id) as last_activity
      from projects p left join users l on l.id = p.lead_user_id left join users pm on pm.id = p.pm_user_id
      where p.id = any($1::int[]) order by p.code`, [ids]);
  const daily = await q(`select project_id, to_char(date_trunc('day', ts), 'YYYY-MM-DD') as d, count(*)::int as n from events
      where kind = 'invoke' and project_id = any($1::int[]) and ts > ${S} group by 1, 2`, [ids]);
  const bySkill = await q(`select project_id, skill, count(*)::int as n from events
      where kind = 'invoke' and project_id = any($1::int[]) and ts > ${S} group by 1, 2`, [ids]);
  const dates = Array.from({ length: days }, (_, i) => new Date(Date.now() - (days - 1 - i) * 864e5).toISOString().slice(0, 10));
  const top = topBy(bySkill, 'project_id');
  const out = projects.map((p) => {
    const spark = dates.map((d) => daily.find((r) => r.project_id === p.id && r.d === d)?.n ?? 0);
    const cover = {};
    for (const r of bySkill) if (r.project_id === p.id) cover[domainOf(r.skill)] = (cover[domainOf(r.skill)] ?? 0) + r.n;
    const t = top.get(p.id);
    return { ...p, id: undefined, spark, coverage: cover, top_agent: t ? display(t.skill) : null, adoption: p.members ? p.active / p.members : 0 };
  });
  const people = await q(`select u.display_name as name, u.title, count(*)::int as invokes, count(distinct e.skill)::int as agents,
      string_agg(distinct p.code, ', ') as projects, max(e.ts) as last_active
      from events e join users u on u.id = e.user_id join projects p on p.id = e.project_id
      where e.kind = 'invoke' and e.project_id = any($1::int[]) and e.ts > ${S} group by u.id, u.display_name, u.title order by invokes desc limit 20`, [ids]);
  const members = await one(`select count(distinct user_id)::int as n from memberships where project_id = any($1::int[])`, [ids]);
  const active = await one(`select count(distinct user_id)::int as n from events where kind = 'invoke' and project_id = any($1::int[]) and ts > ${S}`, [ids]);
  return {
    kpi: { projects: out.length, members: members.n, active: active.n, invokes: out.reduce((a, p) => a + p.invokes, 0),
      invokes_prev: out.reduce((a, p) => a + p.invokes_prev, 0), agents: new Set(bySkill.map((r) => r.skill)).size },
    projects: out, domains: PHASES, people, trend: await trend(days, ids), days,
  };
}

async function projectView(u, code, days) {
  const S = since(days);
  const p = await one(`select p.*, l.display_name as lead, pm.display_name as pm from projects p
      left join users l on l.id = p.lead_user_id left join users pm on pm.id = p.pm_user_id where upper(p.code) = upper($1)`, [code ?? '']);
  if (!p) throw new HttpError(404, 'unknown project');
  if (!(u.role === 'it_admin' || p.pm_user_id === u.id || p.lead_user_id === u.id)) throw new HttpError(403, 'only the project lead, its PM or IT can see this project');
  const team = await q(`select u.id, u.display_name as name, u.title, case when u.id = p.lead_user_id then 'Lead' else 'Member' end as role,
      exists (select 1 from sessions s where s.user_id = u.id and s.kind = 'device' and not s.revoked and s.expires_at > now()) as linked,
      (select max(ts) from events e where e.user_id = u.id and e.project_id = p.id and e.kind = 'invoke') as last_active,
      (select count(*)::int from events e where e.user_id = u.id and e.project_id = p.id and e.kind = 'invoke' and e.ts > ${S}) as invokes,
      (select string_agg(distinct e.tool, ', ') from events e where e.user_id = u.id and e.project_id = p.id) as tools
      from memberships m join users u on u.id = m.user_id join projects p on p.id = m.project_id
      where p.id = $1 order by invokes desc, name`, [p.id]);
  const perUser = await q(`select user_id, skill, count(*)::int as n from events where project_id = $1 and kind = 'invoke' and ts > ${S} group by 1, 2`, [p.id]);
  const top = topBy(perUser, 'user_id');
  const agentRows = await q(`select skill,
      count(*) filter (where kind = 'invoke' and ts > ${S})::int as invokes,
      count(distinct user_id) filter (where kind = 'invoke' and ts > ${S})::int as users,
      count(*) filter (where kind = 'install')::int as installs,
      max(ts) filter (where kind = 'invoke') as last_used
      from events where project_id = $1 group by skill order by invokes desc`, [p.id]);
  const agents = agentRows.map((r) => ({ ...r, display: display(r.skill), domain: domainOf(r.skill) }));
  const coverage = PHASES.map((d) => {
    const rows = agents.filter((a) => a.domain === d);
    return { domain: d, invokes: rows.reduce((x, a) => x + a.invokes, 0), agents: rows.filter((a) => a.invokes).length };
  });
  const active7 = await one(`select count(distinct user_id)::int as n from events where project_id = $1 and kind = 'invoke' and ts > now() - interval '7 days'`, [p.id]);
  return {
    project: { code: p.code, name: p.name, description: p.description, lead: p.lead, pm: p.pm },
    kpi: { members: team.length, active7: active7.n, invokes: agents.reduce((x, a) => x + a.invokes, 0), agents: agents.filter((a) => a.invokes).length,
      domains: coverage.filter((c) => c.invokes).length, domains_total: PHASES.length, linked: team.filter((t) => t.linked).length },
    team: team.map((t) => ({ ...t, id: undefined, top_agent: top.get(t.id) ? display(top.get(t.id).skill) : null })),
    agents, unused: agents.filter((a) => a.installs && !a.invokes), coverage,
    trend: await trend(days, [p.id]), feed: await feed([p.id], 20), days,
  };
}

export const GET = handle(async (req) => {
  const u = await requireUser(req);
  const view = param(req, 'view');
  const days = RANGES.includes(Number(param(req, 'days'))) ? Number(param(req, 'days')) : 30;
  if (view === 'it') {
    if (u.role !== 'it_admin') throw new HttpError(403, 'IT view is for IT admins');
    return json(200, await itView(days));
  }
  if (view === 'portfolio') {
    if (!['it_admin', 'pm'].includes(u.role)) throw new HttpError(403, 'portfolio view is for project managers');
    return json(200, await portfolioView(u, days));
  }
  if (view === 'project') {
    if (u.role === 'developer') throw new HttpError(403, 'project view is for leads, PMs and IT');
    const code = param(req, 'code');
    if (!code) {
      const mine = await q(`select code, name from projects where $2 = 'it_admin' or pm_user_id = $1 or lead_user_id = $1 order by code`, [u.id, u.role]);
      return json(200, { choose: mine });
    }
    return json(200, await projectView(u, code, days));
  }
  throw new HttpError(400, 'view must be it, portfolio or project');
});
