# EY SDLC Agent Launchpad: Planning Pack

This folder is the complete plan for building, publishing and distributing a catalogue of reusable SDLC "agents" (packaged as **Agent Skills**) that developers can install into the coding agent they already use. Claude Code builds everything from these documents. **No code lives in this folder, only the plan.**

## What we are building

| # | Deliverable | What it is |
|---|---|---|
| 1 | **SDLC Agent Launchpad** (19 agents) | Instruction-based skills covering the full SDLC: orchestration with human gates, discovery and design, code development, code review and optimization, testing and security, release. They are configurable to EY coding guidelines, the project's tech stack and industry best practice. |
| 2 | **Agent Accelerator Toolkits** (6 kits, 15 skills) | Skills that bundle **executable Python scripts** for deterministic work such as scanning, auditing, parsing reports and generating manifests. The agent runs the script, reads the structured output and acts on it. |
| 3 | **Launchpad website** | An EY-branded catalogue page (the layout from `reference/04-target-layout-sketch.png`). Users pick their coding agent, select agents or toolkits, then download a bundle or copy a one-line install command. |
| 4 | **`ey-agents` CLI** | A zero-dependency Node CLI run with `npx` that installs selected skills into `.claude/`, `.github/`, `.agents/` or `.vibes/` and sets up the project profile. |
| 5 | **GitHub repository + CI** | The single source of truth. CI validates skills, tests scripts, builds downloads, the Claude Code plugin marketplace and the site. |

### Name chosen for the second catalogue

**Agent Accelerator Toolkits** (short form: "Accelerator Toolkits"). "Accelerator" is established consulting vocabulary for reusable IP. "Toolkit" signals that something executable ships inside, so the name is distinct from the instruction-only Launchpad agents.
Alternatives if you prefer: *Executable Agent Toolkits*, *Agent Power Tools*, *Scripted Skill Packs*.

## Supported coding agents (verified December 2026)

| Coding agent | Project install path | User (global) path |
|---|---|---|
| Claude Code | `.claude/skills/<skill>/` | `~/.claude/skills/<skill>/` |
| GitHub Copilot (VS Code agent mode, Copilot CLI, cloud agent) | `.github/skills/<skill>/` (also reads `.claude/skills` and `.agents/skills`) | `~/.copilot/skills/<skill>/` (also reads `~/.agents/skills`) |
| OpenAI Codex | `.agents/skills/<skill>/` | `~/.agents/skills/<skill>/` |
| Google Antigravity | `.agents/skills/<skill>/` (legacy `.agent/skills` still read) | `~/.gemini/config/skills/<skill>/` (legacy `~/.gemini/antigravity/skills/`) |
| Salesforce Agentforce Vibes | `.vibes/skills/<skill>/` | Global scope exists in the UI but no path is documented, so v1 supports project scope only |

All five tools read the same `SKILL.md` format (the open Agent Skills specification at agentskills.io), so **one skill folder works everywhere** and only the destination folder changes.

## Files in this pack

| File | Purpose |
|---|---|
| `01-architecture-and-repo-structure.md` | Architecture, full directory tree, authoring conventions, project-context layer, build pipeline, distribution, governance, CI |
| `02-launchpad-agent-specs.md` | Specs for all 19 Launchpad agents (frontmatter description, workflow, inputs, outputs, guardrails) |
| `03-accelerator-toolkit-specs.md` | Specs for 6 kits and 15 script-backed skills (script CLIs, output schema, tests) |
| `04-launchpad-site-spec.md` | Website information architecture, EY visual system, components, bundle builder |
| `CLAUDE_CODE_PROMPT.md` | **The prompt to paste into Claude Code** |
| `reference/` | Your screenshots: the agent catalogue slide, the gated delivery journey, the skill-library page and the target layout sketch |

## How to use

1. Put the **official EY logo** file (SVG preferred) at `planning/reference/brand/ey-logo.svg`. Claude Code is instructed not to draw or approximate it.
2. Put your **coding-agent icons** in `planning/reference/brand/agent-icons/`, named exactly `claude-code.svg`, `github-copilot.svg`, `codex.svg`, `antigravity.svg` and `agentforce-vibes.svg` (SVG preferred; PNG at least 128×128 is acceptable). The site uses them on the "Choose your coding agent" picker, on each card's download button and in the bundle tray. Until they exist, Claude Code shows text-label chips and does not draw the vendor logos itself.
3. Put EY's **official coding guideline documents** in `planning/reference/ey-guidelines/`, in any format. Until then, the standards packs ship with industry-default content clearly marked `REPLACE WITH EY OFFICIAL`.
4. Open this folder (`SDLC/`) in Claude Code, start in **plan mode**, and paste the contents of `CLAUDE_CODE_PROMPT.md`.
5. Approve the plan Claude Code shows you. It then builds phase by phase, commits after each phase, and stops before pushing to GitHub.

## Build phases (what Claude Code will do)

| Phase | Output | Exit check |
|---|---|---|
| 0 | Repo scaffold, `CLAUDE.md`, `catalog.yaml`, skill validator | Validator runs green on an empty catalogue |
| 1 | 19 Launchpad skills + standards packs + templates | All skills pass validation and the trigger evals are written |
| 2 | 15 Toolkit skills + Python scripts + pytest suites | `pytest` green; every script supports `--help` and JSON output |
| 3 | Build pipeline: registry, zips, Claude plugin marketplace | `claude plugin validate .` passes; generated files are reproducible |
| 4 | `ey-agents` CLI | Integration tests install into a temp repo for all 5 targets |
| 5 | Launchpad website | Builds statically; Lighthouse accessibility ≥ 95; bundle builder works |
| 6 | CI/CD, docs, first release | Workflows green on a PR; v1.0.0 tag ready; push only after your approval |

## Scope changes after the planning pack

- 2026-12-09, product owner decision: the Salesforce Deployment Agent (`ey-salesforce-deployment`), the `salesforce` toolkit kit (`ey-apex-static-scan`, `ey-sf-metadata-inventory`, `ey-sf-deploy-validate`) and the `salesforce-delivery-pack` bundle are out of scope and removed. The specs for them in 01 to 03 are kept for reference only and override nothing. Agentforce Vibes stays a supported install target, and the Salesforce DX scaffold stack and Apex/LWC standards pack stay.

> **Scope change (2026-12-11, product owner):** the catalogue grows to 40 Launchpad agents in 8 domains (new phases `06-planning-estimation` and `07-operations`, ids kept for URL stability, order set in `catalog.yaml`). Identified usage reporting replaces the "no telemetry" rule for the demo: sign-in, laptop linking and the Agent Review Cockpit (IT, Project Manager, Project Lead), stored in Neon Postgres via `api/` functions. See `docs/usage-reporting.md`. Toolkit scripts stay offline.
