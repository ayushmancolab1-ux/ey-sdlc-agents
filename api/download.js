import { currentUser } from './_lib/auth.js';
import { SKILLS, TOOLS } from './_lib/catalog.js';
import { q } from './_lib/db.js';
import { handle, HttpError, param, redirect } from './_lib/http.js';

// Signed-in downloads: records who downloaded which agent, then hands over the static zip.
// shortcut: the zip itself stays a public static file, so this gates the normal path, not direct links; serve zips from here for real access control
export const GET = handle(async (req) => {
  const skill = param(req, 'skill');
  const tool = param(req, 'tool');
  if (!SKILLS.has(skill) || !TOOLS.has(tool)) throw new HttpError(400, 'unknown skill or tool');
  const zip = `/downloads/skill/${tool}/${skill}.zip`;
  const u = await currentUser(req);
  if (!u) return redirect(`/signin/?next=${encodeURIComponent(`/agents/${skill}/${tool}/`)}`);
  await q(`insert into events (user_id, skill, skill_version, tool, kind, source) values ($1, $2, $3, $4, 'download', 'site')`,
    [u.id, skill, SKILLS.get(skill).version, tool]);
  return redirect(zip);
});
