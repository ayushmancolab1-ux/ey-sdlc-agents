import { hashPassword } from './auth.js';
import { SKILLS } from './catalog.js';

// Demo organisation: fictional people and projects. Runs once, only when DEMO_PASSWORD is set.
const PEOPLE = [
  ['it.admin', 'Rohan Mehta', 'IT Platform Admin', 'it_admin'],
  ['arjun.sharma', 'Arjun Sharma', 'Project Manager', 'pm'],
  ['kavya.reddy', 'Kavya Reddy', 'Project Manager', 'pm'],
  ['vikram.nair', 'Vikram Nair', 'Project Lead', 'lead'],
  ['priya.patel', 'Priya Patel', 'Project Lead', 'lead'],
  ['ananya.gupta', 'Ananya Gupta', 'Project Lead', 'lead'],
  ['rahul.verma', 'Rahul Verma', 'Project Lead', 'lead'],
  ['meera.krishnan', 'Meera Krishnan', 'Project Lead', 'lead'],
  ['aditya.rao', 'Aditya Rao', 'Senior Developer', 'developer'],
  ['karthik.s', 'Karthik Subramanian', 'Developer', 'developer'],
  ['sneha.joshi', 'Sneha Joshi', 'QA Engineer', 'developer'],
  ['ravi.iyer', 'Ravi Iyer', 'Data Engineer', 'developer'],
  ['pooja.desai', 'Pooja Desai', 'Frontend Developer', 'developer'],
  ['imran.sheikh', 'Imran Sheikh', 'DevOps Engineer', 'developer'],
  ['divya.menon', 'Divya Menon', 'Developer', 'developer'],
  ['nikhil.agarwal', 'Nikhil Agarwal', 'Backend Developer', 'developer'],
  ['siddharth.k', 'Siddharth Kulkarni', 'Site Reliability Engineer', 'developer'],
  ['ayesha.khan', 'Ayesha Khan', 'Business Analyst', 'developer'],
  ['harpreet.singh', 'Harpreet Singh', 'Mobile Developer', 'developer'],
  ['neha.bhatt', 'Neha Bhatt', 'Security Engineer', 'developer'],
  ['manish.pillai', 'Manish Pillai', 'Developer', 'developer'],
  ['tanvi.saxena', 'Tanvi Saxena', 'Developer', 'developer'],
];

// code, name, description, pm, lead, members, preferred skills (weighted first)
const PROJECTS = [
  ['PAY', 'Payments Modernisation', 'Moving card and transfer processing to cloud services.', 'arjun.sharma', 'vikram.nair',
    ['aditya.rao', 'nikhil.agarwal', 'neha.bhatt', 'imran.sheikh', 'manish.pillai'],
    ['ey-code-review', 'ey-api-development', 'ey-security-testing', 'ey-contract-testing', 'ey-code-generation', 'ey-threat-modeling', 'ey-cicd-pipeline', 'ey-test-case-generation', 'ey-secrets-scan', 'ey-deployment-strategy']],
  ['CRM', 'Customer 360 Portal', 'One web portal for customer history, cases and offers.', 'arjun.sharma', 'priya.patel',
    ['pooja.desai', 'divya.menon', 'sneha.joshi', 'ayesha.khan'],
    ['ey-ui-development', 'ey-requirements-analyst', 'ey-ux-wireframing', 'ey-accessibility-review', 'ey-code-review', 'ey-test-case-generation', 'ey-backlog-prioritization', 'ey-estimation', 'ey-test-execution']],
  ['DATA', 'Data Platform Migration', 'Migrating the reporting warehouse to a lakehouse platform.', 'kavya.reddy', 'ananya.gupta',
    ['ravi.iyer', 'nikhil.agarwal', 'siddharth.k', 'tanvi.saxena'],
    ['ey-data-modeling', 'ey-database-migration', 'ey-infrastructure-as-code', 'ey-performance-optimization', 'ey-performance-testing', 'ey-test-data-generation', 'ey-code-review', 'ey-observability', 'ey-raid-log']],
  ['MOB', 'Field Service Mobile App', 'Offline-first mobile app for field engineers.', 'arjun.sharma', 'rahul.verma',
    ['harpreet.singh', 'pooja.desai', 'sneha.joshi', 'karthik.s'],
    ['ey-ui-development', 'ey-code-generation', 'ey-test-case-generation', 'ey-defect-resolution', 'ey-accessibility-review', 'ey-sprint-planning', 'ey-code-optimization', 'ey-flaky-test-detector']],
  ['RISK', 'Risk Analytics Dashboard', 'Operational risk dashboards for the risk office.', 'kavya.reddy', 'meera.krishnan',
    ['siddharth.k', 'imran.sheikh', 'neha.bhatt', 'divya.menon', 'karthik.s'],
    ['ey-incident-triage', 'ey-observability', 'ey-runbook-authoring', 'ey-post-incident-review', 'ey-change-management', 'ey-release-readiness', 'ey-code-review', 'ey-dependency-analysis', 'ey-tech-debt-assessment']],
];

const NOT_ONBOARDED = new Set(['tanvi.saxena', 'manish.pillai']);
const DEVICES = ['MacBook Pro', 'ThinkPad X1', 'Dell XPS', 'MacBook Air', 'Surface Laptop'];

export async function seed(run) {
  const pw = process.env.DEMO_PASSWORD;
  if (!pw) return;
  const won = await run(`insert into meta (key, value) values ('seeded', now()::text) on conflict do nothing returning key`, []);
  if (!won.length) return; // another instance already seeded

  // shortcut: one hash shared by every demo account (same password, saves cold-start time); real users get their own
  const hash = await hashPassword(pw);
  const ids = new Map();
  for (const [username, name, title, role] of PEOPLE) {
    const r = await run(`insert into users (username, display_name, title, password_hash, role) values ($1,$2,$3,$4,$5)
      on conflict (username) do update set display_name = excluded.display_name returning id`, [username, name, title, hash, role]);
    ids.set(username, r[0].id);
  }
  const pids = new Map();
  for (const [code, name, desc, pm, lead, members] of PROJECTS) {
    const r = await run(`insert into projects (code, name, description, pm_user_id, lead_user_id) values ($1,$2,$3,$4,$5)
      on conflict (code) do update set name = excluded.name returning id`, [code, name, desc, ids.get(pm), ids.get(lead)]);
    pids.set(code, r[0].id);
    for (const m of [lead, ...members]) await run('insert into memberships values ($1,$2) on conflict do nothing', [r[0].id, ids.get(m)]);
  }

  let s = 7;
  const rnd = () => ((s = (s * 1103515245 + 12345) % 2147483648) / 2147483648);
  const pick = (arr) => arr[Math.floor(rnd() ** 1.6 * arr.length)]; // skewed to the front: preferred items first

  // device links for everyone onboarded
  let d = 0;
  for (const [username, , , role] of PEOPLE) {
    if (NOT_ONBOARDED.has(username) || role === 'it_admin') continue;
    await run(`insert into sessions (token_hash, user_id, kind, label, created_at, last_used, expires_at)
      values ($1, $2, 'device', $3, now() - ($4 || ' days')::interval, now() - ($5 || ' hours')::interval, now() + interval '300 days')
      on conflict do nothing`, [`seed-${username}`, ids.get(username), DEVICES[d++ % DEVICES.length], String(20 + (d * 7) % 60), String(1 + (d * 5) % 40)]);
  }

  const ev = { ts: [], user: [], project: [], skill: [], version: [], tool: [], kind: [], source: [] };
  const push = (ts, user, project, skill, tool, kind, source) => {
    const cur = SKILLS.get(skill)?.version ?? '1.0.0';
    ev.ts.push(ts.toISOString()); ev.user.push(user); ev.project.push(project); ev.skill.push(skill);
    ev.version.push(rnd() < 0.12 ? '0.9.0' : cur); ev.tool.push(tool); ev.kind.push(kind); ev.source.push(source);
  };
  const now = Date.now();
  for (const [code, , , , lead, members, prefs] of PROJECTS) {
    const skills = prefs.filter((n) => SKILLS.has(n));
    if (!skills.length) continue;
    const started = 30 + Math.floor(rnd() * 55); // project ramp: days ago agents started
    for (const username of [lead, ...members]) {
      if (NOT_ONBOARDED.has(username)) continue;
      const toolPref = rnd() < 0.55 ? ['claude-code', 'github-copilot', 'codex', 'antigravity'] : ['github-copilot', 'claude-code', 'antigravity', 'codex', 'agentforce-vibes'];
      const intensity = 0.6 + rnd() * 2.6;
      const installed = new Set();
      for (let day = started; day >= 0; day--) {
        const date = new Date(now - day * 864e5);
        if ([0, 6].includes(date.getUTCDay()) && rnd() < 0.85) continue;
        const ramp = 1 - day / (started + 20);
        const n = Math.floor(rnd() * intensity * (1 + ramp * 2));
        for (let k = 0; k < n; k++) {
          const skill = pick(skills);
          const tool = pick(toolPref);
          const at = new Date(date.getTime() - Math.floor(rnd() * 9 * 3600e3));
          if (!installed.has(skill)) {
            installed.add(skill);
            if (rnd() < 0.35) push(new Date(at.getTime() - 3600e3), ids.get(username), pids.get(code), skill, tool, 'download', 'site');
            push(new Date(at.getTime() - 1800e3), ids.get(username), pids.get(code), skill, tool, 'install', 'cli');
          }
          push(at, ids.get(username), pids.get(code), skill, tool, 'invoke', rnd() < 0.7 ? 'hook' : 'skill');
        }
      }
      // one or two agents installed and never used: shows on the lead's "installed, unused" list
      const idle = skills[skills.length - 1 - Math.floor(rnd() * 2)];
      if (!installed.has(idle)) push(new Date(now - (5 + rnd() * 20) * 864e5), ids.get(username), pids.get(code), idle, toolPref[0], 'install', 'cli');
    }
  }
  await run(`insert into events (ts, user_id, project_id, skill, skill_version, tool, kind, source)
    select * from unnest($1::timestamptz[], $2::int[], $3::int[], $4::text[], $5::text[], $6::text[], $7::text[], $8::text[])`,
  [ev.ts, ev.user, ev.project, ev.skill, ev.version, ev.tool, ev.kind, ev.source]);
}

export const DEMO_USERS = PEOPLE.map(([username, , , role]) => ({ username, role }));
