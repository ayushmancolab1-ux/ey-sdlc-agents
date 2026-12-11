import { clearCookie, createSession, publicUser, requireUser, currentUser, sessionCookie, sha256, verifyPassword } from './_lib/auth.js';
import { one, q } from './_lib/db.js';
import { action, body, clientIp, handle, HttpError, json } from './_lib/http.js';

const MAX_FAILS = 8; // per username + IP in 15 minutes
const MAX_USER_FAILS = 30; // per username from any IP in 15 minutes: stops IP rotation, bounds lockout abuse

async function myProjects(u) {
  const rows = await q(
    `select p.code, p.name,
            case when p.pm_user_id = $1 then 'pm' when p.lead_user_id = $1 then 'lead' else 'member' end as my_role
       from projects p
      where $2 = 'it_admin' or p.pm_user_id = $1 or p.lead_user_id = $1
         or exists (select 1 from memberships m where m.project_id = p.id and m.user_id = $1)
      order by p.code`, [u.id, u.role]);
  return rows;
}

export const GET = handle(async (req) => {
  const a = action(req);
  if (a === 'me') {
    const u = await currentUser(req);
    if (!u) return json(200, { user: null });
    return json(200, { user: publicUser(u), projects: await myProjects(u) });
  }
  if (a === 'devices') {
    const u = await requireUser(req);
    const rows = await q(
      `select substr(token_hash, 1, 12) as id, label, created_at, last_used from sessions
        where user_id = $1 and kind = 'device' and not revoked and expires_at > now() order by created_at desc`, [u.id]);
    return json(200, { devices: rows });
  }
  throw new HttpError(404, 'unknown action');
});

export const POST = handle(async (req) => {
  const a = action(req);
  if (a === 'login') {
    const { username, password } = await body(req, 2048);
    if (typeof username !== 'string' || typeof password !== 'string' || !username || !password) throw new HttpError(400, 'username and password are required');
    const key = sha256(`${username.toLowerCase()}|${clientIp(req)}`);
    const userKey = sha256(`user|${username.toLowerCase()}`);
    const knownKey = sha256(`ok|${username.toLowerCase()}|${clientIp(req)}`);
    const fails = await one(`select count(*) filter (where key = $1 and ts > now() - interval '15 minutes')::int as ip,
        count(*) filter (where key = $2 and ts > now() - interval '15 minutes')::int as total,
        count(*) filter (where key = $3 and ts > now() - interval '30 days')::int as known
      from login_attempts where key in ($1, $2, $3)`, [key, userKey, knownKey]);
    // The per-username cap would let anyone lock a known account; places that signed in before keep working.
    if (fails.ip >= MAX_FAILS || (fails.total >= MAX_USER_FAILS && !fails.known)) throw new HttpError(429, 'too many attempts; wait 15 minutes');
    const u = await one('select * from users where lower(username) = lower($1)', [username]);
    if (!u || !(await verifyPassword(password, u.password_hash))) {
      await q('insert into login_attempts (key) values ($1), ($2)', [key, userKey]);
      throw new HttpError(401, 'wrong username or password');
    }
    await q('delete from login_attempts where key in ($1, $2, $3)', [key, userKey, knownKey]);
    await q('insert into login_attempts (key) values ($1)', [knownKey]);
    const token = await createSession(u.id, 'web', 'browser');
    return json(200, { user: publicUser(u) }, { 'set-cookie': sessionCookie(token) });
  }
  if (a === 'logout') {
    const u = await currentUser(req);
    if (u) await q('update sessions set revoked = true where token_hash = $1', [u.token_hash]);
    return json(200, { ok: true }, { 'set-cookie': clearCookie() });
  }
  if (a === 'revoke') {
    const u = await requireUser(req);
    const { id } = await body(req, 512);
    if (typeof id !== 'string' || !/^[0-9a-f]{12}$/.test(id)) throw new HttpError(400, 'bad device id');
    const r = await q(`update sessions set revoked = true where user_id = $1 and kind = 'device' and substr(token_hash, 1, 12) = $2 returning label`, [u.id, id]);
    return json(r.length ? 200 : 404, { revoked: r.length });
  }
  throw new HttpError(404, 'unknown action');
});
