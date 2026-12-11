---
name: ey-repo-map
description: >-
  Maps an unfamiliar repository: language breakdown, directory structure, entry points, build and test
  commands, frameworks detected, and an internal module dependency graph in Mermaid, written as a REPO_MAP.md
  onboarding draft. Use when the user is new to a codebase, asks how a repo is organised, wants an
  architecture overview, onboarding notes or a module dependency diagram. Not for change-impact analysis of a
  specific diff (use ey-dependency-analysis).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). Optional: git, to honour .gitignore exactly. No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "architecture-api"
  owner: "ey-sdlc-agents"
---

# Repository Map
Builds a deterministic first map of a repository (what it is written in, where it starts, how to build and test it, and how its modules depend on each other) as a REPO_MAP.md draft for onboarding.

## When to use
- "I'm new to this repo, how is it organised?", "give me an architecture overview", "where does this app start?".
- "How do I build and run the tests here?" when there is no up-to-date README.
- "Draw the module dependency diagram", "are there circular dependencies between our modules?".
- When **ey-solution-architect**, **ey-technical-design** or **ey-code-review** needs a factual picture of the codebase first.

## When not to use
- What a specific change or PR affects: use **ey-dependency-analysis**.
- Choosing which tests to run for a change: use **ey-test-impact-select**.
- Third-party libraries and their vulnerabilities: use **ey-dependency-audit** or **ey-sbom-generate**.
- API contracts: use **ey-openapi-diff**.

## Before you start
<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

## Workflow
1. Run the script with `--help` first (see *Scripts*). Don't read the script source unless it fails.
2. Run it with `--format json` and read `summary`, then `artifacts`. For a very large repository, narrow it with `--include 'services/billing/**'` or lower `--depth`.
3. Check the draft against the code before you present it. Open one or two entry points and one manifest, and confirm that the detected frameworks and commands are right. Fix anything the heuristics got wrong (see [detection rules](references/detection-rules.md) for what is and is not detected).
4. Add the judgement the script cannot make: one paragraph on what the system does, the main request or data flow through the modules, and the parts a newcomer should read first.
5. If there are `EY-MAP-001` findings (circular module dependencies), mention them as design debt. Don't fix them as part of mapping.
6. Show the map in chat. When the user wants it kept, run again with `--save`. That writes `docs/sdlc/REPO_MAP.md` (or `<paths.docs>/REPO_MAP.md`), and you can then add your step 4 notes to that file.

## Scripts
Run `python3 scripts/repo_map.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/repo_map.py --path <repo> --format json
python3 scripts/repo_map.py --path <repo> --depth 2 --max-nodes 30
python3 scripts/repo_map.py --path <repo> --save          # also writes docs/sdlc/REPO_MAP.md
```
- Flags: `--depth N` sets the directory tree depth (default 3). `--max-nodes N` caps the modules drawn in the Mermaid graph (default 60, keeping the largest). The JSON always lists every module and edge.
- **Extra output:** with `--save`, besides the usual report under `.ey-agents/reports/ey-repo-map/`, the script writes the markdown map to `<paths.docs>/REPO_MAP.md` under `--path` (default `docs/sdlc/REPO_MAP.md`). That is the only file it writes inside the repository, and it overwrites the previous one.
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error.
- JSON: `summary.files`, `summary.lines`, `summary.primary_language`, `summary.frameworks`, `summary.modules`, `summary.edges`, `summary.cycles`. In `artifacts`:
  - `languages[]` holds `{language, files, lines}`, and `tree[]` holds `{path, depth, files}`.
  - `entry_points[]` holds `{file, line, kind, detail}`, and `commands[]` holds `{kind, tool, command, cwd, source}`.
  - `frameworks[]` holds `{name, source}`, `modules[]` holds `{name, files, in_graph}`, and `edges[]` holds `{from, to, imports}`.
  - `mermaid` is the graph source, and `truncated` is true when `--max-nodes` dropped modules from the graph.
- Findings are informational: `EY-MAP-001` (low) is a circular dependency between modules, and `EY-MAP-002` (info) means no test command was detected.

## Output
- A chat summary: the primary language and frameworks, how to build and test, the entry points, and the Mermaid module graph, followed by your step 4 notes and any open questions.
- With `--save`: `docs/sdlc/REPO_MAP.md` (an onboarding draft for the team to correct) and `.ey-agents/reports/ey-repo-map/<YYYYMMDD-HHMM>.{md,json}`.

## Guardrails
- Label the map a **draft**. It comes from heuristics (manifests, file names and import statements), not from running the build.
- Never run the detected build, test or start commands unless the user asks. Present them for the user to run.
- Don't overwrite a hand-written `docs/sdlc/REPO_MAP.md` without asking. `--save` replaces the file, so check whether it exists first.
- Don't invent modules, dependencies or frameworks that the output doesn't show. Mark anything you inferred yourself as inferred.

## Works with
- **ey-solution-architect** and **ey-technical-design** use the map as their starting point for an existing codebase.
- **ey-dependency-analysis** goes from this static map to the impact of a specific change.
- **ey-code-health-scan** adds complexity hotspots per module, and **ey-openapi-diff** covers the API contracts found in the repo.
