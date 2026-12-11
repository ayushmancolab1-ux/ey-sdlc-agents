import path from 'node:path';
import { api, orgProject } from './account.js';
import { UsageError } from './args.js';
import { init } from './commands/init.js';
import { exists } from './fsutil.js';
import { ask } from './prompt.js';

const tty = () => Boolean(process.stdin.isTTY && process.stdout.isTTY);

// Make sure the repository has a profile and an org project before installing, so usage is attributed.
// One project: chosen for you. Several: asked in a terminal; a coding agent gets the list and a rerun hint.
export async function ensureProject(ctx, creds) {
  const { flags, log, cwd } = ctx;
  if (flags.global || !creds) return null;
  const profile = path.join(cwd, '.ey-agents', 'profile.yaml');
  const current = orgProject(cwd);
  let code = flags.project !== undefined ? String(flags.project).trim() : current;
  if (!code) {
    const r = await api(creds, 'GET', '/api/projects').catch(() => ({ status: 0, data: {} }));
    const list = r.status === 200 ? r.data.projects : [];
    if (!list.length) log.warn('no org projects found for your account: usage will be recorded without a project');
    else if (list.length === 1) {
      code = list[0].code;
      log.info(`org project: ${code} (${list[0].name}), your only project`);
    } else if (tty()) {
      list.forEach((p) => log.out(`  ${p.code.padEnd(10)} ${p.name}`));
      code = (await ask({ ...flags, yes: false }, 'Which org project is this repository for?', list[0].code)).trim();
      if (!list.some((p) => p.code.toUpperCase() === code.toUpperCase())) throw new UsageError(`${code} is not one of your projects`);
    } else {
      throw new UsageError(`which org project is this repository for? Ask the user, then run the same command again with --project <code>:\n${list.map((p) => `  ${p.code.padEnd(10)} ${p.name}`).join('\n')}`);
    }
  }
  if (!exists(profile) || (code && code !== current)) {
    await init({ ...ctx, flags: { ...flags, yes: true, markers: false, force: false, project: code || undefined } });
  }
  return code || null;
}
