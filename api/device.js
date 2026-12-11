import { randomInt } from 'node:crypto';
import { createSession, newToken, publicUser, requireUser, sha256 } from './_lib/auth.js';
import { one, q } from './_lib/db.js';
import { action, body, handle, HttpError, json } from './_lib/http.js';

// Device code flow (like the GitHub CLI): the laptop shows a code, the user approves it on the signed-in site.
const LETTERS = 'BCDFGHJKLMNPQRSTVWXZ'; // no vowels or look-alikes, so codes never spell words
const userCode = () => Array.from({ length: 8 }, (_, i) => (i === 4 ? '-' : '') + LETTERS[randomInt(LETTERS.length)]).join('');
const cleanLabel = (s) => String(s ?? '').replace(/[^\w .()-]/g, '').slice(0, 60) || 'Laptop';

export const POST = handle(async (req) => {
  const a = action(req);
  if (a === 'start') {
    const { label } = await body(req, 1024);
    const device = newToken();
    const code = userCode();
    await q(`insert into device_codes (device_hash, user_code, label, expires_at) values ($1, $2, $3, now() + interval '10 minutes')`,
      [sha256(device), code, cleanLabel(label)]);
    const origin = new URL(req.url).origin;
    return json(200, { device_code: device, user_code: code, verification_uri: `${origin}/link/?code=${code}`, interval: 3, expires_in: 600 });
  }
  if (a === 'approve') {
    const u = await requireUser(req);
    if (u.session_kind !== 'web') throw new HttpError(403, 'approve on the website');
    const { user_code, label } = await body(req, 1024);
    const code = String(user_code ?? '').toUpperCase().replace(/[^A-Z]/g, '');
    const formatted = `${code.slice(0, 4)}-${code.slice(4, 8)}`;
    const r = await q(`update device_codes set user_id = $1, status = 'approved', label = coalesce(nullif($3, ''), label)
      where user_code = $2 and status = 'pending' and expires_at > now() returning label`, [u.id, formatted, label ? cleanLabel(label) : '']);
    if (!r.length) throw new HttpError(404, 'that code is unknown or expired; run ey-agents login again');
    return json(200, { linked: r[0].label });
  }
  if (a === 'poll') {
    const { device_code } = await body(req, 1024);
    if (typeof device_code !== 'string') throw new HttpError(400, 'device_code is required');
    const row = await one('select * from device_codes where device_hash = $1', [sha256(device_code)]);
    if (!row) throw new HttpError(404, 'unknown device code');
    if (row.status === 'approved') {
      // single use: the code is consumed as the token is issued
      const used = await q(`update device_codes set status = 'used' where device_hash = $1 and status = 'approved' returning user_id, label`, [row.device_hash]);
      if (!used.length) throw new HttpError(410, 'code already used');
      const token = await createSession(used[0].user_id, 'device', used[0].label);
      const user = await one('select * from users where id = $1', [used[0].user_id]);
      return json(200, { status: 'approved', token, user: publicUser(user) });
    }
    if (row.status === 'used' || new Date(row.expires_at) < new Date()) throw new HttpError(410, 'code expired; run ey-agents login again');
    return json(200, { status: 'pending' });
  }
  throw new HttpError(404, 'unknown action');
});
