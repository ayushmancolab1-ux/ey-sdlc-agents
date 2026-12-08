import os from 'node:os';
import path from 'node:path';
import { readJson, writeJson } from './fsutil.js';

// .ey-agents/lock.json in the project (or ~/.ey-agents/lock.json for --global installs).
export function lockPath(cwd, global) {
  return path.join(global ? os.homedir() : cwd, '.ey-agents', 'lock.json');
}

const SKILL_NAME = /^[a-z0-9][a-z0-9-]{0,63}$/;

// lock.json is committed to repositories, so it is untrusted input: keep only entries whose folder is
// a catalogue tool folder for this scope and whose key is a plain skill name. Anything else could make
// update/remove write or delete outside the skill folders.
export function readLock(file, { catalog, global = false, onDrop = () => {} } = {}) {
  const raw = readJson(file, null);
  const lock = raw && typeof raw === 'object' && !Array.isArray(raw) ? raw : { schema_version: 1 };
  const skills = lock.skills && typeof lock.skills === 'object' ? lock.skills : {};
  const allowed = new Set((catalog?.tools ?? []).map((t) => (global ? t.global : t.project)).filter(Boolean));
  lock.skills = {};
  for (const [name, e] of Object.entries(skills)) {
    if (!SKILL_NAME.test(name) || !Array.isArray(e?.installs)) {
      onDrop(`ignored lock entry '${name}'`);
      continue;
    }
    const installs = e.installs.filter((i) => {
      const ok = typeof i?.dir === 'string' && allowed.has(i.dir);
      if (!ok) onDrop(`ignored lock folder '${i?.dir}' for ${name} (not a known skills folder)`);
      return ok;
    });
    if (installs.length) lock.skills[name] = { ...e, installs };
  }
  return lock;
}

export function writeLock(file, lock) {
  const sorted = Object.fromEntries(Object.entries(lock.skills).sort(([a], [b]) => (a < b ? -1 : 1)));
  writeJson(file, { ...lock, skills: sorted });
}

export function recordInstall(lock, skill, dir, tools, source) {
  const e = (lock.skills[skill.name] ??= { installs: [] });
  Object.assign(e, { version: skill.version, sha256: skill.sha256 });
  lock.source = source;
  e.installs = e.installs.filter((i) => i.dir !== dir).concat([{ dir, tools }]);
  e.installs.sort((a, b) => (a.dir < b.dir ? -1 : 1));
}

export function recordRemove(lock, name, dir) {
  const e = lock.skills[name];
  if (!e) return;
  e.installs = e.installs.filter((i) => i.dir !== dir);
  if (!e.installs.length) delete lock.skills[name];
}
