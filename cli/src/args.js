// Minimal argv parser: `<command> [positionals] [--flag value | --flag=value | --bool]`.
const BOOL = new Set(['global', 'yes', 'force', 'help', 'version', 'markers', 'json', 'dry-run', 'no-browser', 'no-hooks']);

export function parseArgs(argv) {
  const out = { command: null, names: [], flags: {} };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const [k, inline] = a.slice(2).split(/=(.*)/s, 2);
      if (BOOL.has(k)) out.flags[k] = inline === undefined ? true : inline !== 'false';
      else if (inline !== undefined) out.flags[k] = inline;
      else if (i + 1 < argv.length && !argv[i + 1].startsWith('--')) out.flags[k] = argv[++i];
      else throw new UsageError(`--${k} needs a value`);
    } else if (a === '-y') out.flags.yes = true;
    else if (a === '-h') out.flags.help = true;
    else if (!out.command) out.command = a;
    else out.names.push(a);
  }
  return out;
}

export function list(value) {
  return String(value ?? '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

export class UsageError extends Error {}
