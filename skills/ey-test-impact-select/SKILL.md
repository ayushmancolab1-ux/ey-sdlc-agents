---
name: ey-test-impact-select
description: >-
  Selects the tests affected by a code change by mapping changed files (git diff against a base branch) to test
  files through naming conventions and import graphs for Python, JavaScript/TypeScript, Java and Apex, and prints
  ready-to-run test commands. Use when the user asks which tests to run for a change, wants faster test runs,
  test impact analysis, or a targeted regression scope. Not for writing tests.
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only) and git. Prints pytest, Jest, Vitest, Maven, Gradle and sf commands but does not run them. No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "test-intelligence"
  owner: "ey-sdlc-agents"
---

# Test Impact Selector
Works out which tests a change can break, explains why each one was picked, and prints the commands to run them.

## When to use
- "Which tests should I run for this change?", "what's the regression scope of my branch?".
- "The full suite takes too long; run only what's affected."
- Before pushing or opening a PR, or when **ey-test-execution** needs a targeted test list.

## When not to use
- Writing new tests: use **ey-test-case-generation**.
- Running the tests and reporting failures: use **ey-test-execution** (feed it the commands from here).
- Finding which code is not tested at all: use **ey-coverage-gap-report**.
- Wider change-impact analysis across services and APIs: use **ey-dependency-analysis**.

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
2. Pick the base: the PR's target branch (usually `main` or `origin/main`). Make sure it is fetched. The diff uses the merge-base form `BASE...HEAD`, so only the branch's own commits count. Uncommitted edits are not included; ask the user to commit or stash first if they matter.
3. Run with `--format json` and read `summary.run_all`, `summary.run_all_reasons`, then `artifacts.tests` (each with `reason` and `chain`) and `artifacts.commands`.
4. If `run_all` is false, give the user the `selected` commands. If it is true, explain each reason and recommend the `all` commands; offer the selected tests as a quick first pass only.
5. If the user wants them run, hand the commands to **ey-test-execution** or run them with the user's approval.

See [the mapping rules and confidence model](references/mapping-rules.md).

## Scripts
Run `python3 scripts/test_impact.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/test_impact.py --path <repo> --base main --format json
python3 scripts/test_impact.py --path <repo> --base origin/main --head HEAD --runner jest
python3 scripts/test_impact.py --path <repo> --base main --fail-on medium   # exit 1 when a source file maps to no test
```
- `--runner auto|pytest|jest|vitest|maven|gradle|sf` (default `auto`: pytest for Python, Jest or Vitest from `package.json`, Maven or Gradle from the build file, `sf` for Apex).
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error (unknown ref, not a git repository), `3` means git is missing.
- JSON: `summary.changed_files`, `summary.selected_tests`, `summary.run_all`, `summary.confidence`, `summary.run_all_reasons`; `artifacts.changed_files[]` (`file`, `kind`, `tests`), `artifacts.tests[]` (`file`, `reason` = `convention` | `import` | `changed`, `chain`), `artifacts.commands[]` (`runner`, `scope` = `selected` | `all`, `command`), `artifacts.tests_without_runner`.
- Findings: `EY-TIS-001` a changed source file maps to no test (medium); `EY-TIS-002` a build, config or other non-code file changed (low).

## Output
- A chat summary: the changed files, the selected tests with the reason for each, the confidence, and the commands in a `bash` block.
- Optional saved reports: `.ey-agents/reports/ey-test-impact-select/<YYYYMMDD-HHMM>.{json,md}`.

## Guardrails
- When confidence is low, say so plainly and recommend the full suite. Never present a partial selection as enough.
- The selection is static analysis: it misses reflection, dependency injection by configuration, dynamic imports, Apex triggers fired by DML, and end-to-end tests. Say this when it matters for the change.
- Don't run the commands without the user's go-ahead; some suites are slow or touch shared environments (for example `sf` against an org).
- The script is read-only and makes no network calls.

## Works with
- **ey-test-execution** runs the printed commands and reports failures.
- **ey-coverage-gap-report** shows whether the changed lines are covered at all; **ey-test-case-generation** fills the gaps flagged by `EY-TIS-001`.
- **ey-flaky-test-detector** helps when a selected test fails intermittently.
