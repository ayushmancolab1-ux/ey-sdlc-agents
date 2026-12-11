# Usage reporting

The catalogue records who installs and uses which agent, in which coding assistant and for which project, so IT, project managers and project leads can see adoption in the **Agent Review Cockpit** (`/dashboard`). This is a demo build: the organisation, people and history in the hosted demo are fictional.

## What is recorded
| Event | When | Fields |
|---|---|---|
| `download` | A signed-in person downloads a zip on the catalogue | person, agent, agent version, coding assistant, time |
| `install` | `ey-agents add` on a linked laptop | person, agent, version, coding assistant, org project, time |
| `invoke` | An agent is used in a coding assistant on a linked laptop | person, agent, installed version, coding assistant, org project, time, source (`hook` or `skill`) |

**Never recorded:** code, prompts, file contents, file paths, repository names, branch names, commit messages or command output.

## How a laptop is linked
`add` links the laptop and sets the org project the first time it runs; `login` does only the linking.
1. Run `npx github:<org>/ey-sdlc-agents add <skill> --tool <id>` (or `login`). It shows a code and opens `<site>/link`. Run by a coding agent (no terminal), it prints the link and code and stops; after you confirm, the agent runs the same command again.
2. Confirm the code on the website while signed in. The password is only ever typed on the website.
3. The laptop gets a revocable token in `~/.ey-agents/credentials.json` (owner-only permissions) and the reporter `~/.ey-agents/report.mjs`.
4. With your confirmation, `login` adds usage hooks to Claude Code (`~/.claude/settings.json`), GitHub Copilot (`~/.copilot/hooks/ey-agents.json`) and Antigravity (`~/.gemini/config/hooks.json`), only for the tools that are installed. Existing settings are kept; only entries that call `.ey-agents/report.mjs` are ever added or removed.

## How the project is known
`.ey-agents/profile.yaml` holds `org_project: <code>`. `ey-agents init --project <code>` writes it; `ey-agents projects` lists yours. When it is missing, each agent asks once which project the repository belongs to and saves the answer there (step 5 of every agent's "Before you start").

## Coverage per coding assistant
| Coding assistant | How invocations are detected |
|---|---|
| Claude Code | Hooks: `PreToolUse` on the `Skill` tool and `UserPromptExpansion` for typed `/ey-…` commands (payloads verified with Claude Code 2.1). |
| GitHub Copilot | Hooks on `userPromptSubmitted` (`/ey-…`) and `preToolUse` reads of `skills/ey-…/SKILL.md`. Best effort: payload shapes are not fully documented. |
| Antigravity | `PreToolUse` hook on reads of `skills/ey-…/SKILL.md`. Best effort. |
| Codex, Agentforce Vibes | The agent's own report step (`node ~/.ey-agents/report.mjs --skill <name>`). Depends on the agent following it. |

The server drops a second `invoke` for the same person, agent and project within 120 seconds, because a hook and the agent's own step can both report one use. Offline events wait in `~/.ey-agents/queue.jsonl` (at most 500) and are sent with the next one.

## Who sees what
| Role | Dashboards |
|---|---|
| IT admin | IT overview (all agents, people, tools), every portfolio and project |
| Project manager | Portfolio of the projects they manage, and each of those projects |
| Project lead | The projects they lead |
| Developer | No dashboard; their Account page shows their laptops and projects |

## Turning it off
- `ey-agents logout` deletes the token and removes the usage hooks.
- Revoke a laptop on the Account page; its token stops working at once.
- `EY_AGENTS_REQUIRE_LOGIN=0` lets `add` and `update` run without sign-in (offline CI); nothing is reported then.

## Before an organisation rollout
This is identified usage data about people. Agree a privacy notice, a lawful basis, retention (for example 13 months) and access rules with the data protection officer, and replace demo sign-in with the organisation's SSO.
