---
name: ey-dead-code-finder
description: >-
  Finds candidate dead code (unused functions, classes, exports, files and imports) in Python and
  JavaScript/TypeScript projects and reports each candidate with a confidence level for human confirmation.
  Use when the user asks to find unused code, dead code, unused exports or orphan files, or to clean up before
  refactoring. Not for deleting code automatically.
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). Optional: git, to honour .gitignore through git ls-files. No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "code-quality"
  owner: "ey-sdlc-agents"
---

# Dead Code Finder
Lists unused functions, classes, exports, files and imports, each with a confidence level and a reason, so a person can decide what to delete.

## When to use
- "Find dead code", "what's unused in this repo?", "which exports does nobody import?", "find orphan files".
- Before a refactoring or migration, to shrink the code that has to move.
- When **ey-code-optimization** plans a clean-up and needs a deterministic list of candidates.

## When not to use
- Deleting code without review: this skill never does that. It only reports candidates.
- Complexity, duplication or hotspots: use **ey-code-health-scan**.
- Unused or vulnerable third-party packages: use **ey-dependency-analysis** or **ey-dependency-audit**.
- Languages other than Python and JS/TS: review manually and say that the script does not cover them.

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
2. Run it on the whole repository with `--format json`. Scan the whole project even if the user names one folder, then filter the JSON to that folder: `--include` and `--exclude` narrow the scan itself, so the script would miss the imports that keep code alive.
3. Read `summary` (`candidates`, `by_kind`, `by_confidence`, `frameworks`) and `artifacts.entry_points`. Check that the detected entry points make sense; if the project has an entry the script missed (a CLI, a serverless handler, a plugin loaded by name), treat candidates reached only from it as false positives.
4. For each candidate, read `kind`, `symbol`, `confidence` and `reason`. Check the medium- and low-confidence ones with a quick text search for the symbol (strings, templates, config, other repositories). See [the detection rules](references/detection-rules.md) for what each confidence means and what the script cannot see.
5. **Present the candidates** to the user, grouped by confidence (high first), with your own verdict for each: delete, keep (and why) or needs a decision.
6. **Delete only what the user confirms.** Remove whole files with the version-control tool, remove unused imports and exports, and keep changes small.
7. **Then run the tests** (and the type checker or linter if the project has one). If anything fails, restore the deletion that caused it and tell the user.

## Scripts
Run `python3 scripts/dead_code.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/dead_code.py --path <repo> --format json
python3 scripts/dead_code.py --path <repo> --min-confidence high --format json
python3 scripts/dead_code.py --path <repo> --format sarif --output dead-code.sarif
```
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error.
- JSON: `summary.files_scanned`, `summary.candidates`, `summary.by_kind` (function, class, export, file, import), `summary.by_confidence`, `summary.frameworks` and `summary.parse_errors`; `findings[]` uses the standard envelope plus `kind`, `symbol` and `reason`; `artifacts.entry_points[]` (`file`, `kind`) and `artifacts.parse_errors[]`.
- Severity is `low` for high- and medium-confidence candidates and `info` for low-confidence ones.

## Output
- A chat summary: counts by kind and confidence, then a table of candidates (location, kind, symbol, confidence, reason, your verdict), and the question "which of these should I delete?".
- Optional saved reports: `.ey-agents/reports/ey-dead-code-finder/<YYYYMMDD-HHMM>.{json,md,sarif}`.

## Guardrails
- Present the candidates. Delete only what the user confirms, then run the tests.
- Never delete low-confidence candidates (framework conventions, decorated functions, `__all__`, re-exports) without the user explicitly naming them.
- Exports of a published library may be used by other repositories. Ask before removing public API.
- The script is read-only and makes no network calls. Keep deletions in the user's working tree; don't commit unless asked.

## Works with
- **ey-code-optimization** uses the confirmed candidates as the first, safest step of a clean-up.
- **ey-code-health-scan** measures what is left: complexity, duplication and hotspots.
- **ey-test-execution** runs the test suite after deletions.
