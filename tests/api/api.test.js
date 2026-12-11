import assert from 'node:assert/strict';
import { before, test } from 'node:test';
import { useDb, q } from '../../api/_lib/db.js';
import { pglite } from '../../api/_lib/pglite.js';

// Built at runtime so no password-like literal sits in the repo.
const PW = ['t', 'est', '-', 'only', '-', String(Date.now() % 997)].join('');
process.env.DEMO_PASSWORD = PW;
let auth, device, events, stats, download, projects;

before(async () => {
  useDb(await pglite());
  [auth, device, events, stats, download, projects] = await Promise.all(['auth', 'device', 'events', 'stats', 'download', 'projects'].map((n) => import(`../../api/${n}.js`)));
});

const req = (url, { method = 'GET', body, cookie, token, ip = '10.0.0.1' } = {}) => new Request(`http://local${url}`, {
  method,
  headers: { 'x-real-ip': ip, ...(body ? { 'content-type': 'application/json' } : {}), ...(cookie ? { cookie } : {}), ...(token ? { authorization: `Bearer ${token}` } : {}) },
  body: body ? JSON.stringify(body) : undefined,
});

async function signIn(username, password = PW, ip) {
  const r = await auth.POST(req('/api/auth?action=login', { method: 'POST', body: { username, password }, ip }));
  return { status: r.status, cookie: r.headers.get('set-cookie')?.split(';')[0], data: await r.json() };
}

async function deviceToken(cookie) {
  const s = await (await device.POST(req('/api/device?action=start', { method: 'POST', body: { label: 'Test laptop' } }))).json();
  const a = await device.POST(req('/api/device?action=approve', { method: 'POST', body: { user_code: s.user_code }, cookie }));
  assert.equal(a.status, 200);
  const p = await (await device.POST(req('/api/device?action=poll', { method: 'POST', body: { device_code: s.device_code } }))).json();
  return { token: p.token, device_code: s.device_code };
}

test('login: wrong password is refused, right one sets an HttpOnly cookie, repeated failures lock out', async () => {
  assert.equal((await signIn('it.admin', 'nope')).status, 401);
  const ok = await signIn('it.admin');
  assert.equal(ok.status, 200);
  assert.equal(ok.data.user.role, 'it_admin');
  assert.deepEqual(ok.data.user.personas, ['it', 'portfolio', 'project']);
  for (let i = 0; i < 8; i++) await signIn('karthik.s', 'bad', '10.9.9.9');
  assert.equal((await signIn('karthik.s', PW, '10.9.9.9')).status, 429);
  // rotating the client IP does not get round the per-username cap...
  assert.equal((await signIn('ravi.iyer', PW, '10.7.7.7')).status, 200);
  for (let i = 0; i < 30; i++) await signIn('ravi.iyer', 'bad', `10.8.0.${i}`);
  assert.equal((await signIn('ravi.iyer', PW, '10.8.1.1')).status, 429);
  // ...but it cannot lock the owner out of a place they signed in from before
  assert.equal((await signIn('ravi.iyer', PW, '10.7.7.7')).status, 200);
  const me = await (await auth.GET(req('/api/auth?action=me', { cookie: ok.cookie }))).json();
  assert.equal(me.user.username, 'it.admin');
  assert.equal(me.projects.length, 5);
});

test('login rejects non-JSON bodies (CSRF guard)', async () => {
  const r = await auth.POST(new Request('http://local/api/auth?action=login', { method: 'POST', headers: { 'content-type': 'application/x-www-form-urlencoded' }, body: 'username=a&password=b' }));
  assert.equal(r.status, 415);
  // a CORS-safelisted type that merely mentions application/json in a parameter
  const sneaky = await auth.POST(new Request('http://local/api/auth?action=login', { method: 'POST', headers: { 'content-type': 'text/plain; x=application/json' }, body: '{}' }));
  assert.equal(sneaky.status, 415);
  const cross = await auth.POST(new Request('http://local/api/auth?action=logout', { method: 'POST', headers: { 'content-type': 'application/json', 'sec-fetch-site': 'cross-site' }, body: '{}' }));
  assert.equal(cross.status, 403);
});

test('device flow: approve on the site, poll once for a token, codes are single use', async () => {
  const { cookie } = await signIn('aditya.rao');
  const { token, device_code } = await deviceToken(cookie);
  assert.ok(token && token.length > 30);
  const again = await device.POST(req('/api/device?action=poll', { method: 'POST', body: { device_code } }));
  assert.equal(again.status, 410);
  // a device token cannot approve another laptop
  const s = await (await device.POST(req('/api/device?action=start', { method: 'POST', body: {} }))).json();
  const r = await device.POST(req('/api/device?action=approve', { method: 'POST', body: { user_code: s.user_code }, token }));
  assert.equal(r.status, 403);
  const devices = await (await auth.GET(req('/api/auth?action=devices', { cookie }))).json();
  assert.ok(devices.devices.some((d) => d.label === 'Test laptop'));
});

test('events: validated against the catalogue, deduped, project only when the user is a member', async () => {
  const { cookie } = await signIn('aditya.rao');
  const { token } = await deviceToken(cookie);
  const send = async (e) => (await events.POST(req('/api/events', { method: 'POST', body: { events: e }, token }))).json();
  assert.deepEqual(await send([{ kind: 'invoke', skill: 'ey-not-real', tool: 'claude-code', source: 'hook' }]), { accepted: 0, deduped: 0, rejected: 1 });
  const first = await send([{ kind: 'invoke', skill: 'ey-code-review', tool: 'claude-code', project: 'PAY', version: '1.0.0', source: 'hook' },
    { kind: 'invoke', skill: 'ey-code-review', tool: 'claude-code', project: 'PAY', source: 'skill' }]);
  assert.deepEqual(first, { accepted: 1, deduped: 1, rejected: 0 });
  await send([{ kind: 'install', skill: 'ey-code-review', tool: 'codex', project: 'DATA', source: 'cli' }]); // sam is not in DATA
  const rows = await q(`select p.code from events e join users u on u.id = e.user_id left join projects p on p.id = e.project_id
    where u.username = 'aditya.rao' and e.ts > now() - interval '1 minute' order by e.id`);
  assert.deepEqual(rows.map((r) => r.code), ['PAY', null]);
  assert.equal((await events.POST(req('/api/events', { method: 'POST', body: {} }))).status, 401);
});

test('stats: each persona sees only what its role allows', async () => {
  const get = async (user, view) => (await stats.GET(req(`/api/stats?view=${view}`, { cookie: (await signIn(user)).cookie }))).status;
  assert.equal(await get('it.admin', 'it'), 200);
  assert.equal(await get('it.admin', 'project&code=RISK'), 200);
  assert.equal(await get('arjun.sharma', 'portfolio'), 200);
  assert.equal(await get('arjun.sharma', 'it'), 403);
  assert.equal(await get('arjun.sharma', 'project&code=RISK'), 403); // another PM's project
  assert.equal(await get('vikram.nair', 'project&code=PAY'), 200);
  assert.equal(await get('vikram.nair', 'project&code=CRM'), 403);
  assert.equal(await get('vikram.nair', 'portfolio'), 403);
  assert.equal(await get('karthik.s', 'project&code=PAY'), 403);
  const pm = await (await stats.GET(req('/api/stats?view=portfolio', { cookie: (await signIn('arjun.sharma')).cookie }))).json();
  assert.deepEqual(pm.projects.map((p) => p.code), ['CRM', 'MOB', 'PAY']);
  assert.equal(pm.projects[0].spark.length, 30);
  const it = await (await stats.GET(req('/api/stats?view=it&days=90', { cookie: (await signIn('it.admin')).cookie }))).json();
  assert.equal(it.trend.length, 90);
  assert.ok(it.kpi.invokes > 0 && it.agents.length === it.kpi.agents_total);
  const week = await (await stats.GET(req('/api/stats?view=it&days=7', { cookie: (await signIn('it.admin')).cookie }))).json();
  assert.equal(week.trend.length, 7);
  assert.ok(week.kpi.invokes < it.kpi.invokes);
  const odd = await (await stats.GET(req('/api/stats?view=it&days=1;drop', { cookie: (await signIn('it.admin')).cookie }))).json();
  assert.equal(odd.days, 30); // anything but 7, 30 or 90 falls back to 30
});

test('download: signed-out users go to sign-in; signed-in downloads are recorded then redirected', async () => {
  const out = await download.GET(req('/api/download?skill=ey-code-review&tool=claude-code'));
  assert.equal(out.status, 302);
  assert.match(out.headers.get('location'), /^\/signin\/\?next=/);
  const { cookie } = await signIn('pooja.desai');
  const r = await download.GET(req('/api/download?skill=ey-code-review&tool=claude-code', { cookie }));
  assert.equal(r.headers.get('location'), '/downloads/skill/claude-code/ey-code-review.zip');
  const n = await q(`select count(*)::int as n from events e join users u on u.id = e.user_id where u.username = 'pooja.desai' and e.kind = 'download' and e.ts > now() - interval '1 minute'`);
  assert.equal(n[0].n, 1);
  assert.equal((await download.GET(req('/api/download?skill=../etc&tool=claude-code', { cookie }))).status, 400);
});

test('projects: a developer sees only their own projects', async () => {
  const { cookie } = await signIn('aditya.rao');
  const r = await (await projects.GET(req('/api/projects', { cookie }))).json();
  assert.deepEqual(r.projects.map((p) => p.code), ['PAY']);
});
