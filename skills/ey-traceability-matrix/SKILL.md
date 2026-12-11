---
name: ey-traceability-matrix
description: >-
  Builds a requirements traceability matrix linking story or requirement IDs to commits, changed files and
  tests (via tags, annotations or comments), and flags stories without tests and tests without stories, as
  CSV and Markdown for audit and gate evidence. Use when the user asks for traceability, an RTM, audit
  evidence, which stories are tested, or coverage of requirements by tests. Not for code coverage
  percentages (use ey-coverage-gap-report).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only) and git (commit links are skipped outside a git repository). No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "delivery-governance"
  owner: "ey-sdlc-agents"
---

# Requirements Traceability Matrix
Links every story ID to the commits, changed files and tests that implement and verify it, as audit-ready CSV and Markdown.

## When to use
- "Build an RTM", "which stories have tests?", "give me traceability evidence for the audit".
- Before the Code or Release gate, to show that every story in scope is implemented and tested.
- When **ey-release-readiness** or **ey-sdlc-orchestrator** needs a stories-without-tests count.

## When not to use
- Line or branch coverage percentages: use **ey-coverage-gap-report**.
- Writing the missing tests: use **ey-test-case-generation**.
- Writing or refining the stories themselves: use **ey-requirements-analyst**.
- A changelog of the release range: use **ey-release-notes**.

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
2. Find the stories: by default the script reads `docs/sdlc/requirements/*.md` (the **ey-requirements-analyst** output). If the user has a Jira export, add `--stories-csv <file>`. For a release, add `--since <previous tag>`.
3. Run with `--format json`. Read `summary` (`stories_total`, `with_tests`, `without_tests`, `without_commits`, `unknown_test_refs`), then `findings`, then `artifacts.matrix` for the rows.
4. Triage with [the ID conventions](references/id-conventions.md):
   - **EY-RTM-001** (story without tests): check whether a test covers it but lacks the tag. Propose adding `@Tag("STORY-n")` or `// STORY-n`; otherwise list it as a test gap for **ey-test-case-generation**.
   - **EY-RTM-002** (test references an unknown story): usually a typo or a story missing from the requirements. Ask which.
   - **EY-RTM-003** (story without commits): the work may be outside the `--since` range or committed without the ID. Don't treat it as missing work without checking.
5. For gate or audit evidence, run again with `--save` to write `traceability.csv` and `traceability.md` under `.ey-agents/reports/ey-traceability-matrix/`, and link them in the gate pack.

## Scripts
Run `python3 scripts/trace_matrix.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/trace_matrix.py --path <repo> --format json
python3 scripts/trace_matrix.py --path <repo> --stories-csv jira-export.csv --since v1.2.0 --format json
python3 scripts/trace_matrix.py --path <repo> --save --fail-on medium
```
- Flags: `--stories DIR` (default `docs/sdlc/requirements`), `--stories-csv FILE` (Jira export with `Issue key` or `Key` and `Summary` columns), `--id-pattern REGEX` (default `integrations.issue_key_pattern` from the profile, else `[A-Z]+-\d+`), `--since TAG`, `--csv FILE`. Story inputs are relative to `--path`.
- Outputs: the report goes to stdout or `--output` (Markdown: summary, findings, then the full matrix). `--csv FILE` also writes the matrix as CSV. `--save` writes `traceability.csv` and `traceability.md` plus a timestamped report into the reports folder.
- Exit codes: `0` no findings at or above `--fail-on`, `1` some, `2` usage error (no stories found, missing input, bad regex, unknown `--since` ref), `3` git is missing.
- JSON: `summary` as above plus `test_files_scanned`, `commits_scanned`, `git`, `since`; `findings[]` carry `story`; `artifacts.matrix[]` has `id`, `title`, `source` (file:line), `status` (`tested`/`untested`), `tests`, `commits` (12-character SHAs) and `files`.

## Output
- A chat summary: stories total, with tests, without tests; the untested stories; unknown IDs in tests; and the proposed fixes.
- Evidence files with `--save`: `.ey-agents/reports/ey-traceability-matrix/traceability.{csv,md}` (overwritten each run) and `<YYYYMMDD-HHMM>.{md,json}`.

## Guardrails
- A tag or comment is evidence that a test *claims* to cover a story, not proof that it does. Say so in audit evidence.
- Don't add tags to tests or edit requirements without the user's approval.
- Don't mark a story as done or tested on the strength of a commit mention alone.
- The script is read-only and makes no network calls; it never contacts Jira.

## Works with
- **ey-requirements-analyst** writes the story files this reads; **ey-test-case-generation** fills the gaps it finds.
- **ey-release-readiness** and **ey-sdlc-orchestrator** attach the matrix to the Code and Release gates.
- **ey-coverage-gap-report** adds line coverage; **ey-release-notes** lists the changes in the same range.
