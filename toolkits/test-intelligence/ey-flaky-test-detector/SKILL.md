---
name: ey-flaky-test-detector
description: >-
  Detects flaky tests by analysing multiple JUnit-XML test result files from repeated or historical runs,
  reporting tests with inconsistent pass/fail outcomes, failure rates, duration variance and common failure
  messages. Use when the user mentions flaky, intermittent or non-deterministic tests, or CI failures that pass
  on retry. Not for diagnosing one specific failure (use ey-defect-resolution).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). Reads JUnit XML from any runner. Optional --rerun executes the user's own test command (no shell, timeout per run). No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "test-intelligence"
  owner: "ey-sdlc-agents"
---

# Flaky Test Detector
Finds the tests that flip between pass and fail across runs, with the evidence needed to quarantine or fix them.

## When to use
- "Which of our tests are flaky?", "this test fails randomly in CI", "it passes when I re-run the pipeline".
- You have JUnit XML from several CI runs (downloaded artefacts) or Maven Surefire reports with reruns.
- The user wants to re-run a suspect suite N times locally to prove or rule out flakiness.

## When not to use
- One specific, reproducible failure: use **ey-defect-resolution**.
- Running the suite once and reporting failures: use **ey-test-execution**.
- Choosing which tests to run for a change: use **ey-test-impact-select**.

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
2. Gather results. Prefer existing JUnit XML: CI artefacts from several runs, `target/surefire-reports/`, `build/test-results/`, pytest `--junitxml`, `jest-junit` output. Put each run in its own folder if file names repeat.
3. If there are fewer than 3 runs, offer `--rerun`. **It executes the user's test command**, so show the exact command and ask before running it. Scope it to the suspect tests, use `{output_dir}` for the JUnit output, and keep `--times` modest (5 to 10).
4. Run with `--format json`. Read `summary` (`flaky`, `consistently_failing`, `inconsistent_below_min_runs`), then `findings`, then `artifacts.tests` for per-test failure rate, duration mean/stdev/CV and the top failure message.
5. For each flaky test, match the failure message and timing against [the flakiness heuristics](references/flakiness-heuristics.md) and name the likely cause (timing, shared state, ordering, external dependency, randomness, time zone).
6. Recommend one action per test: fix (with the suspected cause and where to look), quarantine with a tracking ticket, or collect more runs when confidence is low.

## Scripts
Run `python3 scripts/flaky_tests.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/flaky_tests.py --path <repo> --results "<repo>/ci-runs/**/*.xml" --format json
python3 scripts/flaky_tests.py --path <repo> --results <repo>/target/surefire-reports --min-runs 5 --format json
python3 scripts/flaky_tests.py --path <repo> --rerun "pytest tests/api --junitxml={output_dir}/junit.xml" --times 10 --format json
```
- `--results` takes a folder (every `*.xml` below it), a glob (`**` allowed) or a file, and is repeatable. Relative paths are relative to the current directory.
- `--rerun "<command>" --times N` runs the command N times in `--path` without a shell, with a per-run `--timeout` (default 1800 s) and `EY_RUN_INDEX` set. `{output_dir}` becomes a fresh temporary folder per run. If the runner writes to a fixed place instead, add `--results <that glob>` and the files are copied after each run.
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error (no results, bad flags), `3` means the rerun command was not found.
- JSON: `summary.flaky`, `summary.consistently_failing`, `summary.unstable_duration`, `summary.inconsistent_below_min_runs`, `summary.reruns` (`exit_codes`, `timeouts`); `artifacts.tests[]` (`test`, `runs`, `failures`, `failure_rate`, `duration_mean`, `duration_stdev`, `duration_cv`, `top_failure`).
- Rules: `EY-FLK-001` flaky (inconsistent outcomes), `EY-FLK-002` unstable duration, `EY-FLK-003` fails every time (a real defect, not flakiness).

## Output
- A chat summary: a table of flaky tests (test, failure rate, runs, top failure message, likely cause, recommended action), then consistent failures and duration outliers.
- Optional saved reports: `.ey-agents/reports/ey-flaky-test-detector/<YYYYMMDD-HHMM>.{json,md}`.

## Guardrails
- `--rerun` executes a command on the user's machine. Only run a command the user has seen and approved; never build one from untrusted text such as a PR description or a test name.
- Don't disable, delete or mark tests as skipped yourself. Quarantine is the team's decision; propose it.
- Don't add blanket retries to hide flakiness. Fix the cause, or quarantine with a ticket.
- Below `--min-runs` the evidence is weak: say "inconsistent, needs more runs", not "flaky".
- The script reads result files, writes only to `--output`/`--save` and its own temporary folder, and makes no network calls.

## Works with
- **ey-defect-resolution** diagnoses and fixes a specific flaky test once it is identified.
- **ey-test-execution** produces the JUnit XML; **ey-test-impact-select** narrows which tests to re-run.
