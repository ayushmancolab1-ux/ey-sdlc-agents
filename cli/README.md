# ey-agents CLI

A zero-dependency Node (18 or later) CLI that installs EY SDLC agent skills into the folders each coding agent reads. Run it straight from GitHub with your existing git credentials:

```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents init --yes
npx github:ayushmancolab1-ux/ey-sdlc-agents add ey-code-review ey-test-case-generation --tool claude-code,github-copilot
npx github:ayushmancolab1-ux/ey-sdlc-agents add bundle:sdlc-testing-security --tool codex
npx github:ayushmancolab1-ux/ey-sdlc-agents list --catalog toolkit
npx github:ayushmancolab1-ux/ey-sdlc-agents update
npx github:ayushmancolab1-ux/ey-sdlc-agents doctor
npx github:ayushmancolab1-ux/ey-sdlc-agents bundle bundle:sdlc-code-development --tool agentforce-vibes --out code-dev.zip
```

To pin a version, use `npx github:ayushmancolab1-ux/ey-sdlc-agents#v2026.12.1 …`. Alternatively, pass `--ref <tag>`, which makes a sparse clone into `~/.cache/ey-agents`.

| Tool id | Project folder | Global folder (`--global`) |
|---|---|---|
| `claude-code` | `.claude/skills` | `~/.claude/skills` |
| `github-copilot` | `.github/skills` | `~/.copilot/skills` |
| `codex` | `.agents/skills` | `~/.agents/skills` |
| `antigravity` | `.agents/skills` | `~/.gemini/config/skills` |
| `agentforce-vibes` | `.vibes/skills` | not supported in v1 |

**Dedupe.** Copilot also reads `.claude/skills` and `.agents/skills`, and Codex and Antigravity share `.agents/skills`. The CLI therefore writes the smallest set of folders that covers every chosen tool:
- `claude-code` with `github-copilot` writes only `.claude/skills`.
- `codex` with `antigravity` (with or without `github-copilot`) writes `.agents/skills` once.

Use `--layout per-tool` to write every tool's own folder.

**Safety:**
- `.ey-agents/lock.json` records each install's sha256. `add`, `update` and `remove` never overwrite or delete a locally modified skill unless you confirm or pass `--force`.
- The CLI edits only skill folders and `.ey-agents/`. It changes `AGENTS.md`, `CLAUDE.md` and `.github/copilot-instructions.md` only with `--markers` or after you confirm.
- `add` and `update` need a linked laptop (`login`). Installs and agent use are reported with your user, org project, agent, version and coding assistant; never code or prompts. `logout` removes the token and the usage hooks. See [docs/usage-reporting.md](../docs/usage-reporting.md).

The tool map comes from `catalog.yaml`, through the generated `cli/catalog.json`. To develop or test against another checkout, set `EY_AGENTS_SOURCE=<path to a built repo>`.
