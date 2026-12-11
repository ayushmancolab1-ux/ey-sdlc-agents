import { parseArgs, UsageError } from './args.js';
import { add } from './commands/add.js';
import { bundle } from './commands/bundle.js';
import { doctor } from './commands/doctor.js';
import { init } from './commands/init.js';
import { listCmd } from './commands/list.js';
import { login, logout, projects, whoami } from './commands/login.js';
import { remove } from './commands/remove.js';
import { update } from './commands/update.js';
import { makeLogger } from './context.js';
import { lockPath, readLock } from './lockfile.js';
import { resolveSource } from './source.js';

const COMMANDS = { add, remove, list: listCmd, update, init, doctor, bundle, login, logout, whoami, projects };

export const HELP = `ey-agents: install EY SDLC agent skills into your coding agent

Usage: npx github:<org>/ey-sdlc-agents <command> [options]

Commands
  login [--label <name>] [--no-browser] [--no-hooks]   link this laptop to your account (code confirmed on the website)
  logout | whoami | projects [--json]
  init [--project <code>]       create .ey-agents/profile.yaml (detected defaults with --yes); --markers adds a
                                pointer block to AGENTS.md / CLAUDE.md / .github/copilot-instructions.md
  list [--catalog launchpad|toolkit] [--phase 03] [--kit <id>] [--json]
  add <skill...|bundle:<id>> --tool <ids> [--project <code>] [--global] [--layout dedupe|per-tool] [--ref <tag>] [--yes] [--force]
                                links the laptop and sets the org project first if that was not done yet
  remove <skill...> [--tool <ids>] [--global] [--force]
  update [<skill...>] [--dry-run] [--yes] [--force]
  doctor                        check paths, duplicate skills, Python for toolkits, profile
  bundle <skill...> --tool <id> --out bundle.zip   offline zip, same layout as the site downloads

Tools: claude-code, github-copilot, codex, antigravity, agentforce-vibes (aliases: claude, copilot, vibes)
Dedupe: claude-code+github-copilot writes .claude/skills only; codex+antigravity(+copilot) write .agents/skills once.
Safety: never overwrites a locally modified skill without asking (--force to skip the question); edits only skill
folders and .ey-agents/ (marker blocks only with --markers or after you confirm).
Usage reporting: add/update need a signed-in laptop. Installs and agent invocations report your user, the org
project (org_project in .ey-agents/profile.yaml), the agent, its version and the coding tool. Never code, prompts
or file contents. logout removes the token and the usage hooks.
`;

export async function main(argv, { cwd = process.cwd() } = {}) {
  const log = makeLogger();
  let args;
  try {
    args = parseArgs(argv);
  } catch (e) {
    log.error(e.message);
    return 2;
  }
  if (args.flags.version) {
    try {
      log.out(resolveSource().catalog.release || '0.0.0');
      return 0;
    } catch (e) {
      log.error(e.message);
      return 2;
    }
  }
  if (args.flags.help || !args.command || args.command === 'help') {
    log.out(HELP);
    return args.command || args.flags.help ? 0 : 2;
  }
  const fn = COMMANDS[args.command];
  if (!fn) {
    log.error(`unknown command '${args.command}'\n\n${HELP}`);
    return 2;
  }
  try {
    const source = resolveSource({ ref: args.flags.ref });
    const sourceInfo = { repo: source.catalog.repo.github, ref: args.flags.ref ?? 'package', release: source.catalog.release };
    const lock = readLock(lockPath(cwd, args.flags.global), { catalog: source.catalog, global: Boolean(args.flags.global) });
    return await fn({ ...args, flags: args.flags, names: args.names, source, sourceInfo, log, cwd, lock });
  } catch (e) {
    log.error(e.message);
    return e instanceof UsageError ? 2 : 1;
  }
}
