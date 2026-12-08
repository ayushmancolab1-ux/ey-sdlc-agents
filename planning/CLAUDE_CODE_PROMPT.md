# Claude Code prompt

Open the `SDLC/` folder in Claude Code, switch to **plan mode** (Shift+Tab), and paste everything between the lines below.

---

You are building **ey-sdlc-agents**: a GitHub repository, CLI and website that distribute a catalogue of SDLC agents, packaged as **Agent Skills** (the open `SKILL.md` standard from agentskills.io), so developers can install them into Claude Code, GitHub Copilot, OpenAI Codex, Google Antigravity and Salesforce Agentforce Vibes.

The complete specification is in `./planning/`. Read **all** of it before planning, in this order:
1. `planning/00-README.md`: scope, supported tools, phases
2. `planning/01-architecture-and-repo-structure.md`: architecture, the exact directory tree, authoring conventions, project-context layer, build pipeline, distribution, governance, CI
3. `planning/02-launchpad-agent-specs.md`: 19 Launchpad agents
4. `planning/03-accelerator-toolkit-specs.md`: 6 kits, 15 script-backed skills
5. `planning/04-launchpad-site-spec.md`: the website
6. Look at every image in `planning/reference/`, especially `04-target-layout-sketch.png` (target layout) and `01-agent-catalogue-slide.png` (phase grouping and card copy).

The folder skeleton already exists: `agents/<phase>/<agent>/` and `toolkits/<kit>/<skill>/`, each holding a `.gitkeep`. Fill those folders; don't rename or move them. Delete each `.gitkeep` once its folder has real files.

Where the planning docs and your defaults disagree, the planning docs win. If something is ambiguous or seems wrong, list it in your plan as a question rather than guessing. Before you start, also check the current docs for each tool's skill folder paths (Claude Code, GitHub Copilot, Codex, Antigravity, Agentforce Vibes) and the Claude Code plugin marketplace schema. If anything changed since the planning pack was written (December 2026), tell me and update `planning/01` §7.1.

## Non-negotiables
- **Source layout:** Launchpad agents live in `agents/<phase>/<agent>/` and toolkit skills in `toolkits/<kit>/<skill>/`, mirroring the catalogue slide. Display metadata lives in `catalog.yaml`. The flat `skills/<name>/` folder is **generated** by `tools/flatten.py` and committed (for `gh skill`, `npx skills` and Copilot discovery); never hand-edit it. The registry, zips, `plugins/`, `.claude-plugin/marketplace.json` and site data are generated too.
- Each skill's `name` equals its folder name (e.g. `ey-code-review`) and is unique across the repo.
- **Portable frontmatter only:** `name`, `description`, `license`, `compatibility` (toolkits), `metadata`. No `allowed-tools`, no tool-specific fields.
- SKILL.md body follows the heading order in `01 §4.2`. Keep it ≤ 300 lines and move detail into `references/` and `assets/`. Use the frontmatter descriptions from the spec docs nearly verbatim, and keep every "Not for…" boundary.
- Toolkit scripts: Python 3.10+, **stdlib only** (optional extras detected at runtime and declared via PEP 723), the common flags, JSON envelope, SARIF and exit codes from `03 §A`, read-only on source, no network except `ey-dependency-audit` with `--offline` support. Each has pytest suites with positive and negative fixtures, ≥ 85% coverage.
- CLI: plain ESM JavaScript, Node ≥ 18, **zero runtime dependencies, no build step**, runnable as `npx github:<org>/ey-sdlc-agents …`. It implements the target path map **and the dedupe rule** in `01 §7.1`.
- Site: Astro static, EY tokens from `04 §2`, light theme, layout per the sketch. **Do not draw, trace or approximate the EY logo or any vendor logo.** Use only the files in `planning/reference/brand/` (`ey-logo.svg`, `agent-icons/*.svg`). If a file is missing, use a labelled placeholder or text chip and print a build warning.
- HCL standards packs: if `planning/reference/hcl-guidelines/` contains documents, distil them into the packs with rule IDs. If it doesn't, write industry-default packs and put the banner `REPLACE WITH HCL OFFICIAL` at the top of each one.
- No secrets, client names or personal data anywhere. No telemetry.

## Plan first
In plan mode, produce:
1. A phase-by-phase plan matching `00-README.md` (phases 0–6) with the files each phase creates.
2. Your open questions (e.g. GitHub org name, license wording, hosting).
3. Any deviations from the planning pack you recommend, with reasons.

Then **stop and wait for my approval.**

## Execute (after approval)
Work through phases 0 → 6. For each phase:
- Use a task list. Run the phase's exit check from `00-README.md` (validator, pytest, `node --test`, `astro build`, `claude plugin validate .` where available) and fix failures before moving on.
- Commit with a conventional-commit message (`feat(agents): add phase 03 review agents`). Don't push.
- Print a short phase report: what was built, check results, and anything deferred.

Specific instructions:
- **Phase 0:** `git init` (branch `main`); write `CLAUDE.md` (conventions for working in this repo, condensed from `planning/01`), `AGENTS.md` (pointer), `README.md`, `catalog.yaml`, `tools/validate.py`, `tools/sync.py`, `tools/flatten.py`, `shared/` scaffolding, `.gitignore`, `pyproject.toml`, root `package.json`.
- **Phase 1:** write the 19 agents in `agents/`. Use your skill-creator know-how. Write each agent's `evals/<name>.yaml` (≥ 5 should-trigger and ≥ 5 should-not-trigger prompts, including confusable sibling agents), then check the descriptions don't overlap (the validator's similarity check).
- **Phase 2:** build `shared/python/_ey_common.py` and `_ey_parsers.py` first and vendor them via `tools/sync.py`; then each toolkit skill in `toolkits/` with its tests. Create small sample repos under `tests/sample-repos/` (java-spring, ts-react, salesforce-dx) for fixtures.
- **Phase 3:** the build pipeline (`tools/build_*.py`, `npm run build`, flatten into `skills/`) and the generated-files drift check.
- **Phase 4:** the CLI with integration tests for all 5 targets, project and global (temp HOME), including the dedupe cases.
- **Phase 5:** the site. Afterwards, start the dev server and use a browser to check the home page, an agent page, a toolkit page, the tool picker with my agent icons, the bundle tray and a real zip download. Then report Lighthouse scores.
- **Phase 6:** GitHub Actions (`ci.yml` matrix ubuntu/windows/macos, `release.yml`, `pages.yml`), `docs/`, `CONTRIBUTING.md`, `SECURITY.md`, `CODEOWNERS` with placeholder owners, PR and issue templates, `CHANGELOG.md`.

## Pushing to GitHub
When phase 6 is green, **ask me** for the GitHub org/repo name and visibility. Then:
1. Create the repo with `gh repo create` (private by default).
2. Push `main`.
3. Confirm the first CI run on `main` is green (`gh run watch`).
4. Tell me what to enable (Pages source = GitHub Actions; private Pages on GitHub Enterprise Cloud if needed).

Don't push, create remotes, change repo settings or tag a release without my explicit go-ahead.

## Definition of done
- `npm run build` is green from a clean clone. Validator, pytest and CLI tests pass on all three OSes in CI.
- 19 Launchpad agents in `agents/<phase>/` and 15 toolkit skills in `toolkits/<kit>/`, each passing validation, each with evals. The flat `skills/` folder matches them exactly.
- `npx github:<org>/ey-sdlc-agents add ey-code-review --tool github-copilot` installs into `.github/skills/ey-code-review/` in a sample repo, and `--tool claude-code,github-copilot` writes only `.claude/skills/` (dedupe).
- The site shows phases 00–05 with cards, the toolkit tiles, a tool picker using my icons, and a bundle tray whose zip unpacks correctly into each tool's folder.
- `/plugin marketplace add ./` works in Claude Code and lists the bundle plugins.

---
