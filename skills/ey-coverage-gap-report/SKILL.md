---
name: ey-coverage-gap-report
description: >-
  Parses test coverage reports (Cobertura XML, JaCoCo XML, LCOV, Istanbul JSON summary, Salesforce Apex coverage
  JSON) and reports files, classes and functions below the coverage threshold, uncovered line ranges, and diff
  coverage for lines changed since a base branch. Use when the user asks about coverage, untested code, coverage
  gaps, why coverage dropped, or what to test next. Not for running tests (use ey-test-execution).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). Optional: git, for --diff-base. Reads existing coverage reports; does not run tests. No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "test-intelligence"
  owner: "ey-sdlc-agents"
---

# Coverage Gap Report
Turns a coverage report into a ranked list of untested files, classes, functions and changed lines, so the next tests go where they matter.

## When to use
- "What's our coverage?", "which files are untested?", "where are the coverage gaps?".
- "Why did coverage drop on this branch?" or "is my change covered?" (diff coverage with `--diff-base`).
- "What should I test next?" before writing tests with **ey-test-case-generation**.
- After **ey-test-execution** or `sf apex run test --code-coverage` has produced a coverage report.

## When not to use
- Running the test suite or producing the coverage report: use **ey-test-execution** (or the project's own test command).
- Choosing which tests a change affects: use **ey-test-impact-select**.
- Writing the missing tests: use **ey-test-case-generation**.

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
2. Find the coverage report. Common locations: `coverage.xml` or `build/reports/cobertura.xml` (Python, .NET), `target/site/jacoco/jacoco.xml` or `build/reports/jacoco/test/jacocoTestReport.xml` (Java), `coverage/lcov.info`, `coverage/coverage-final.json` or `coverage/coverage-summary.json` (Jest, Vitest), and the JSON from `sf apex run test --code-coverage --json` (Apex). If there is none, ask the user to generate one (or use **ey-test-execution**); don't run the suite yourself without asking.
3. Run with `--format json`, one `--report` per file. Add `--diff-base main` (or the PR's base branch) when the question is about a change or a coverage drop.
4. Read `summary` first (`line_pct`, `threshold`, `files_below`, `diff`), then `findings`, then `artifacts.files` for the uncovered line ranges.
5. Prioritise: changed-but-uncovered lines (`EY-COV-005`) first, then the lowest-coverage files that hold business logic, then uncovered functions. Skip generated code, DTOs and trivial getters unless the user asks.
6. Offer next steps: tests to write for the top gaps (hand off to **ey-test-case-generation**), or an exclusion list for files that shouldn't count.

See [the supported formats and how paths are resolved](references/formats.md).

## Scripts
Run `python3 scripts/coverage_gaps.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/coverage_gaps.py --path <repo> --report <repo>/coverage/lcov.info --format json
python3 scripts/coverage_gaps.py --path <repo> --report <repo>/target/site/jacoco/jacoco.xml --diff-base main --format json
python3 scripts/coverage_gaps.py --path <repo> --report apex.json --threshold 75 --fail-on high
```
- `--report FILE` is required and repeatable; reports are merged. `--threshold` defaults to the profile's `testing.coverage_threshold`, else 80.
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error or an unknown report format, `3` means git is missing (only with `--diff-base`).
- JSON: `summary.line_pct`, `summary.files_below`, `summary.classes_below`, `summary.functions_below`, `summary.diff` (`pct`, `changed_coverable_lines`, `covered`); `artifacts.files[]` (`file`, `pct`, `uncovered_ranges`); `artifacts.diff.files[]` and `artifacts.diff.not_in_report`.
- Rules: `EY-COV-001` file below threshold, `EY-COV-002` class below threshold, `EY-COV-003` function below threshold, `EY-COV-004` diff coverage below threshold, `EY-COV-005` changed lines not covered.

## Output
- A chat summary: overall and diff coverage against the threshold, then the top gaps as a table (file, coverage %, uncovered ranges) with a suggested test for each.
- Optional saved reports: `.ey-agents/reports/ey-coverage-gap-report/<YYYYMMDD-HHMM>.{json,md,sarif}`.

## Guardrails
- Report what the coverage file says. If it is older than the code (diff lines missing from the report), say so and ask for a fresh run.
- Don't lower the threshold or add exclusions to make the numbers pass without the user's agreement.
- Coverage shows what ran, not what was checked. Point out tests without assertions if you see them.
- The script is read-only and makes no network calls. It never runs the tests.

## Works with
- **ey-test-execution** produces the coverage reports this skill reads.
- **ey-test-case-generation** writes the tests for the gaps found here.
- **ey-test-impact-select** picks the tests to run for a change Apex coverage gates.
