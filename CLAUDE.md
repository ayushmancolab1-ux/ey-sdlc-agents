# Working in ey-sdlc-agents

This repo distributes the **SDLC Agent Launchpad** (40 instruction skills in 8 domains) and the **Agent Accelerator Toolkits** (12 script-backed skills) as portable Agent Skills (agentskills.io `SKILL.md`). The full specification is in `planning/`. When this file and the planning pack disagree, `planning/` wins.

## Layout: source vs generated
| Path | Kind | Rule |
|---|---|---|
| `agents/<phase>/<skill>/` | SOURCE | Launchpad agents, grouped like the catalogue slide |
| `toolkits/<kit>/<skill>/` | SOURCE | Toolkit skills with `scripts/` |
| `catalog.yaml` | SOURCE | All display metadata (cards, phases, kits, bundles). It must match the folders 1:1 |
| `shared/` | SOURCE | Python helpers, standards packs, snippets and templates, vendored into skills by `tools/sync.py` |
| `evals/<skill>.yaml` | SOURCE | Trigger evals: at least 5 `should_trigger` and 5 `should_not_trigger`, including sibling skills it could be confused with |
| `skills/`, `plugins/`, `.claude-plugin/` | GENERATED, committed | **Never hand-edit.** Rebuild with `npm run build` |
| `toolkits/**/scripts/_ey_*.py`, `ey-coding-standards/references/packs/`, `ey:project-context` marker blocks | GENERATED (vendored) | Edit the `shared/` original, then run `tools/sync.py` |
| `dist/`, `catalogue_frontend/public/downloads/`, `catalogue_frontend/src/data/` | GENERATED, gitignored | |
| `api/` | SOURCE | Vercel functions (Neon Postgres) for sign-in, laptop linking, usage events and persona dashboards. Tests run on PGlite: `tests/api/`. Local: `DEMO_PASSWORD=… node tools/dev-server.mjs` |

## Skill authoring rules (enforced by `tools/validate.py`)
- `name` equals the folder name (`ey-` prefix; lowercase letters, digits and hyphens; at most 64 characters) and is unique across the repo.
- **Frontmatter uses only** `name`, `description`, `license`, `metadata` (`version` semver, `catalog`, `phase` or `kit`, `owner`), and `compatibility` (toolkits only). No `allowed-tools` and no tool-specific keys.
- `description`: at most 1024 characters. Start with a third-person verb, then trigger phrases, then file types and frameworks, then end with a "Not for … (use ey-x)" boundary. It must have < 0.8 similarity to every other description.
- Body headings in this order: `# Display name` → `## When to use` → `## When not to use` → `## Before you start` → `## Workflow` → `## Scripts` (toolkits only) → `## Output` → `## Human gate` (optional) → `## Guardrails` → `## Works with`.
- `SKILL.md` stays at or under 300 lines. Each reference file stays at or under 400 lines. Relative links must resolve. Put detail in `references/` and `assets/`.
- Placeholder standards content carries the banner `REPLACE WITH EY OFFICIAL`.
- Never commit secrets, client names or personal data. Tests build secret-like fixtures at runtime from fragments.

## Toolkit scripts (planning/03 §A)
- Python 3.10+, standard library only. Optional extras are detected at runtime and declared in a PEP 723 header.
- Common flags: `--path --format md|json|sarif --output --save --fail-on --profile --include --exclude --quiet --version`.
- Output: the JSON envelope (`shared/python/report.schema.json`) plus SARIF for scanners.
- Exit codes: 0 ok, 1 findings at or above `--fail-on`, 2 usage error, 3 missing dependency.
- Scripts are read-only on source and have no network access (the only exception is `ey-dependency-audit`, which supports `--offline`). Subprocesses use `shell=False` with timeouts.
- SKILL.md wording: "Run `python3 scripts/<x>.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found."

## Commands
```bash
uv venv --python 3.12 .venv && uv pip install --python .venv -r pyproject.toml --extra dev
npm run sync          # vendor shared/ into skills
npm run validate      # strict validation (use `python tools/validate.py` while folders are pending)
npm run build         # sync → flatten → validate → registry → downloads → plugins → site
npm test              # pytest + node --test
```
`tools/py.mjs` picks `.venv` Python, then `python3`, then `py -3`.

## Conventions
- Conventional commits (`feat(agents): …`, `fix(toolkits): …`, `ci: …`). Never push or tag without explicit approval.
- CLI (`cli/`): plain ESM, Node ≥ 18, zero dependencies, no build step.
- Catalogue site (`catalogue_frontend/`, called "site" in `planning/`): Astro static. EY tokens live only in `styles/tokens.css`. Never draw or approximate the EY logo or vendor logos; use only the files in `planning/reference/brand/`.
- `.ghenv` holds a token. It is gitignored. Never print or commit it.
