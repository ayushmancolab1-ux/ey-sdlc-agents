---
name: ey-code-health-scan
description: >-
  Runs a deterministic code-health scan that measures file size, function length, cyclomatic complexity and
  duplicated code blocks across Python, Java, JavaScript/TypeScript, C#, Go and Apex, then ranks
  maintainability hotspots. Use when the user asks for code metrics, complexity, duplication, technical-debt
  hotspots, maintainability scoring, or a baseline before refactoring. Not for security issues (use
  ey-secrets-scan or ey-security-testing).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). Optional: lizard (pip install lizard) for more accurate complexity in Java, JS/TS, C# and Go; git, for churn-weighted hotspots. No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "code-quality"
  owner: "ey-sdlc-agents"
---

# Code Health Scanner
Measures complexity, size and duplication deterministically, then ranks the functions most worth refactoring.

## When to use
- "How complex is this codebase?", "find duplicated code", "where is our technical debt?", "give me code metrics".
- Before a refactoring, to set a baseline, and after it, to show the before/after numbers.
- When **ey-code-review** or **ey-code-optimization** needs objective complexity, duplication and hotspot data.

## When not to use
- Secrets or credentials in code: use **ey-secrets-scan**. A security review: use **ey-security-testing**.
- Unused functions, exports or files: use **ey-dead-code-finder**.
- Slow code or queries: use **ey-performance-optimization**.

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
2. Run the scan with `--format json`. Narrow it with `--include "src/**"` when the user names an area. Add `--top 20` for a longer hotspot list and `--save` to keep the report under `.ey-agents/reports/ey-code-health-scan/`.
3. Read `summary` first: `files`, `functions`, `avg_cc`, `max_cc`, `duplication_pct`, `clone_groups` and `hotspots`. Check `summary.churn_source`: if it is `none`, the hotspot ranking ignores change frequency, so say so.
4. Read `findings`: EY-CH-001 (complexity), EY-CH-002 (long function), EY-CH-003 (large file), EY-CH-004 (duplicated block, with every location in `occurrences`). Thresholds and how each metric is measured are in [the thresholds guide](references/thresholds.md).
5. Explain the top hotspots: the function, why it ranks high (CC, length, churn) and one concrete refactoring for each (extract method, guard clauses, lookup table, extract the duplicated block).
6. If the project has its own limits, propose a `code_health` block for `.ey-agents/profile.yaml` and let the user approve it.

## Scripts
Run `python3 scripts/code_health.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/code_health.py --path <repo> --format json
python3 scripts/code_health.py --path <repo> --format json --top 20 --min-dup-lines 8
python3 scripts/code_health.py --path <repo> --include "src/**" --fail-on high --format json
python3 scripts/code_health.py --path <repo> --format sarif --output health.sarif
```
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error (bad path, flag or profile value).
- JSON: `summary.files`, `summary.functions`, `summary.avg_cc`, `summary.max_cc`, `summary.duplication_pct`, `summary.clone_groups`, `summary.hotspots[]` (`name`, `file`, `line`, `cc`, `length`, `churn`, `score`), `summary.engine` (`builtin` or `lizard`), `summary.churn_source` (`git` or `none`) and `summary.thresholds`. `artifacts.functions[]` ranks every function; `artifacts.files[]` has per-file metrics; `artifacts.clone_groups[]` lists every clone group.

## Output
- A chat summary: the headline numbers, the top hotspots table and the findings that matter most, each with a suggested refactoring.
- Optional saved reports: `.ey-agents/reports/ey-code-health-scan/<YYYYMMDD-HHMM>.{json,md,sarif}`.

## Guardrails
- Report and recommend only. Don't refactor unless the user asks; hand refactoring to **ey-code-optimization**, which runs the tests before and after.
- Don't change thresholds in the profile without the user's approval.
- Treat the numbers as signals, not verdicts: a long but flat function (for example a mapping table) can be fine. Say when that is the case.
- The script is read-only and makes no network calls. It runs `git log` only when `--path` is inside a repository.

## Works with
- **ey-code-review** and **ey-code-optimization** fold the metrics and hotspots into their reviews and refactoring plans.
- **ey-dead-code-finder** finds unused code to delete before refactoring the rest.
- **ey-coverage-gap-report** shows whether the hotspots are covered by tests before anyone changes them.
