import os from 'node:os';
import path from 'node:path';
import { readJson, writeJson } from './fsutil.js';

// .ey-agents/lock.json in the project (or ~/.ey-agents/lock.json for --global installs).
export function lockPath(cwd, global) {
  return path.join(global ? os.homedir() : cwd, '.ey-agents', 'lock.json');
}

export function readLock(file) {
  const lock = readJson(file, null) ?? { schema_version: 1, skills: {} };
  lock.skills ??= {};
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
