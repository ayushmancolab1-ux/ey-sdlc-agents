import { requireUser } from './_lib/auth.js';
import { q } from './_lib/db.js';
import { handle, json } from './_lib/http.js';

// Projects the caller can attribute work to: the CLI's `init` and the agents' "which project?" question use this.
export const GET = handle(async (req) => {
  const u = await requireUser(req);
  const rows = await q(
    `select p.code, p.name from projects p
      where p.status = 'active' and ($2 = 'it_admin' or p.pm_user_id = $1 or p.lead_user_id = $1
         or exists (select 1 from memberships m where m.project_id = p.id and m.user_id = $1))
      order by p.code`, [u.id, u.role]);
  return json(200, { projects: rows });
});
