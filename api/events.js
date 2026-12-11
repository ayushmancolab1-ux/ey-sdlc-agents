import { requireUser } from './_lib/auth.js';
import { SKILLS, TOOLS } from './_lib/catalog.js';
import { one, q } from './_lib/db.js';
import { body, handle, HttpError, json } from './_lib/http.js';

const KINDS = new Set(['install', 'invoke']);
const SOURCES = new Set(['cli', 'hook', 'skill']);
const DEDUPE_SECONDS = 120; // a hook and the SKILL.md step can both report one invocation

export const POST = handle(async (req) => {
  const u = await requireUser(req);
  const b = await body(req, 32_768);
  const list = (Array.isArray(b.events) ? b.events : [b]).slice(0, 50);
  const recent = await one(`select count(*)::int as n from events where user_id = $1 and ts > now() - interval '1 minute'`, [u.id]);
  if (recent.n > 240) throw new HttpError(429, 'too many events');
  let accepted = 0, deduped = 0, rejected = 0;
  for (const e of list) {
    const ok = e && KINDS.has(e.kind) && SKILLS.has(e.skill) && (e.tool == null || TOOLS.has(e.tool)) && SOURCES.has(e.source ?? 'cli');
    if (!ok) { rejected++; continue; }
    const project = typeof e.project === 'string' && e.project
      ? await one(`select p.id from projects p where upper(p.code) = upper($1)
          and ($3 = 'it_admin' or p.pm_user_id = $2 or p.lead_user_id = $2 or exists (select 1 from memberships m where m.project_id = p.id and m.user_id = $2))`,
        [e.project.slice(0, 40), u.id, u.role])
      : null;
    if (e.kind === 'invoke') {
      const dup = await one(`select 1 as x from events where user_id = $1 and skill = $2 and kind = 'invoke' and project_id is not distinct from $3
          and ts > now() - ($4 || ' seconds')::interval limit 1`, [u.id, e.skill, project?.id ?? null, String(DEDUPE_SECONDS)]);
      if (dup) { deduped++; continue; }
    }
    const version = typeof e.version === 'string' && /^\d+\.\d+\.\d+$/.test(e.version) ? e.version : null;
    await q('insert into events (user_id, project_id, skill, skill_version, tool, kind, source) values ($1,$2,$3,$4,$5,$6,$7)',
      [u.id, project?.id ?? null, e.skill, version, e.tool ?? null, e.kind, e.source ?? 'cli']);
    accepted++;
  }
  return json(200, { accepted, deduped, rejected });
});
