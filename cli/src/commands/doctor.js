import fs from 'node:fs';
import path from 'node:path';
import { exists, treeSha } from '../fsutil.js';
import { lockPath, readLock } from '../lockfile.js';
import { expandDir, findPython } from '../context.js';
import { orgProject, readCreds } from '../account.js';
import { hookState } from '../hooks.js';

// Checks: profile, lock vs disk, duplicate skills visible to one tool, Python for toolkits.
export async function doctor(ctx) {
  const { source, log, cwd } = ctx;
  const problems = [];
  const profile = path.join(cwd, '.ey-agents', 'profile.yaml');
  if (!exists(profile)) log.warn('no .ey-agents/profile.yaml (run init); agents will infer the stack');
  else if (!/^stack:/m.test(fs.readFileSync(profile, 'utf8'))) problems.push('.ey-agents/profile.yaml has no `stack:` section');
  else log.ok('profile: .ey-agents/profile.yaml');

  for (const global of [false, true]) {
    const lock = readLock(lockPath(cwd, global), { catalog: source.catalog, global, onDrop: (m) => problems.push(m) });
    for (const [name, e] of Object.entries(lock.skills)) {
      for (const { dir } of e.installs) {
        const d = path.join(expandDir(dir, cwd), name);
        if (!exists(d)) problems.push(`${dir}/${name} is in the lock but missing on disk`);
        else if (treeSha(d) !== e.sha256) log.warn(`${dir}/${name} has local changes (update will ask before overwriting)`);
      }
    }
  }

  // A tool sees every folder it reads; the same skill in two of them shows up twice in its selector.
  for (const scope of ['project', 'global']) {
    for (const t of source.catalog.tools) {
      const dirs = [t[scope], ...(t[`reads_${scope}`] ?? [])].filter(Boolean);
      const seen = new Map();
      for (const dir of dirs) {
        const abs = expandDir(dir, cwd);
        if (!exists(abs)) continue;
        for (const name of fs.readdirSync(abs)) {
          if (!exists(path.join(abs, name, 'SKILL.md'))) continue;
          if (seen.has(name)) problems.push(`${t.label} sees ${name} twice: ${seen.get(name)} and ${dir}`);
          else seen.set(name, dir);
        }
      }
    }
  }

  const toolkitInstalled = source.catalog.skills.some((s) => s.catalog === 'toolkit' &&
    source.catalog.tools.some((t) => [t.project, t.global].filter(Boolean).some((d) => exists(path.join(expandDir(d, cwd), s.name)))));
  if (toolkitInstalled) {
    const py = findPython();
    if (py) log.ok(`python: ${py.cmd.join(' ')} (${py.version})`);
    else problems.push('toolkit skills are installed but Python 3.10+ was not found (python3 / py -3)');
  }
  const creds = readCreds();
  if (creds) log.ok(`signed in: ${creds.user?.username ?? 'yes'} (${creds.api}); usage hooks: ${hookState().join(', ') || 'none'}`);
  else log.warn('not signed in: add/update will ask you to run login');
  if (exists(profile)) {
    const code = orgProject(cwd);
    if (code) log.ok(`org project: ${code}`);
    else log.warn('no org_project in .ey-agents/profile.yaml: run `init --project <code>` so usage is reported against your project');
  }
  problems.forEach((p) => log.error(p));
  log.info(problems.length ? `${problems.length} problem(s) found` : 'doctor: all good');
  return problems.length ? 1 : 0;
}
