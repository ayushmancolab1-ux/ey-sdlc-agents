import fs from 'node:fs';
import path from 'node:path';

const START = '<!-- ey-agents:start -->';
const END = '<!-- ey-agents:end -->';

// Insert or replace one marker block; idempotent. Returns true when the file changed.
export function upsertBlock(file, body) {
  if (fs.existsSync(file) && fs.lstatSync(file).isSymbolicLink()) throw new Error(`${file} is a symlink; not editing it`);
  const block = `${START}\n${body.trim()}\n${END}`;
  const old = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '';
  const re = new RegExp(`${START}[\\s\\S]*?${END}`);
  const next = re.test(old) ? old.replace(re, block) : `${old}${old && !old.endsWith('\n') ? '\n' : ''}${old ? '\n' : ''}${block}\n`;
  if (next === old) return false;
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, next);
  return true;
}

export function pointerText(dirs) {
  return [
    '## EY SDLC agents',
    'This project uses EY SDLC agent skills. Read `.ey-agents/profile.yaml` for the tech stack, standards packs, gates and paths before starting SDLC work.',
    dirs.length ? `Installed skills live in: ${dirs.map((d) => `\`${d}\``).join(', ')}.` : '',
  ]
    .filter(Boolean)
    .join('\n');
}
