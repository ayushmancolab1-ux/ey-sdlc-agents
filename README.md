# ey-sdlc-agents

**EY SDLC Agent Launchpad** and **Agent Accelerator Toolkits**: reusable SDLC agents packaged as portable [Agent Skills](https://agentskills.io) (`SKILL.md`). Install them into the coding agent you already use. You can configure them for HCL coding guidelines, your project's tech stack and industry best practice.

| Catalogue | What ships | Count |
|---|---|---|
| SDLC Agent Launchpad | Instruction skills across the SDLC: orchestration with human gates, discovery and design, code development, review and optimization, testing and security, release | 19 |
| Agent Accelerator Toolkits | Skills that bundle executable Python 3.10+ scripts for deterministic scans, audits and reports | 15 (6 kits) |

## Supported coding agents

| Coding agent | Project folder | Global folder |
|---|---|---|
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| GitHub Copilot | `.github/skills/` (also reads `.claude/skills`, `.agents/skills`) | `~/.copilot/skills/` (also reads `~/.agents/skills`) |
| OpenAI Codex | `.agents/skills/` | `~/.agents/skills/` |
| Google Antigravity | `.agents/skills/` | `~/.gemini/config/skills/` |
| Salesforce Agentforce Vibes | `.vibes/skills/` | not supported in v1 |

## Install

Replace `YOUR-ORG` with the GitHub organisation that hosts this repository.

**CLI** (Node 18 or later; it uses your existing git credentials, so private repositories work):
```bash
npx github:YOUR-ORG/ey-sdlc-agents init
npx github:YOUR-ORG/ey-sdlc-agents add ey-code-review ey-test-case-generation --tool claude-code,github-copilot
npx github:YOUR-ORG/ey-sdlc-agents add bundle:sdlc-testing-security --tool codex
```

**Claude Code plugin marketplace:**
```text
/plugin marketplace add YOUR-ORG/ey-sdlc-agents
/plugin install sdlc-review-optimization@ey-sdlc-agents
```

**Standard ecosystem CLIs:**
```bash
gh skill install YOUR-ORG/ey-sdlc-agents ey-code-review
npx skills add YOUR-ORG/ey-sdlc-agents --skill ey-code-review -a claude-code
```

**Website:** pick your coding agent, tick the agents you want, then download a zip that is already laid out for that tool, or copy the install command.

## Repository layout

- `agents/<phase>/<skill>/` and `toolkits/<kit>/<skill>/` hold the sources.
- `catalog.yaml` holds display metadata.
- `skills/`, `plugins/` and `.claude-plugin/` are generated. Never edit them by hand.

See [CLAUDE.md](CLAUDE.md) for contributor conventions and `planning/` for the full specification.

## Develop

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv -r pyproject.toml --extra dev
npm ci
npm run build && npm test
```

## Licence

Proprietary, for internal use only. See [LICENSE](LICENSE). Placeholder wording: to be confirmed with legal.
