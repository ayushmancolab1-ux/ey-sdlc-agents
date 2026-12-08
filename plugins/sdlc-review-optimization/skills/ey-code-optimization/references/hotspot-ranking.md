# Hotspot ranking: complexity × churn

A hotspot is code that is both hard to understand and changed often. Ranking by the product of the two finds the refactors that save the most future effort. Complexity alone points at stable legacy code nobody touches; churn alone points at config files and changelogs.

## 1. Measure churn (change frequency)

Count how many commits touched each file in a recent window. Twelve months is a good default; use six for fast-moving repos.

```bash
git log --since="12 months ago" --format= --name-only \
  | grep -v '^$' | sort | uniq -c | sort -rn | head -50
```

- `--format=` suppresses the commit header so only file names remain, one per line per commit.
- Restrict to source: append `-- src/` (or `force-app/` for Salesforce) after the options, or filter with `grep -E '\.(java|ts|tsx|py|cs|cls)$'`.
- Exclude noise: lockfiles, generated code, snapshots, migrations, `CHANGELOG.md`.
- Renames split history. If a file was moved, add `--follow` per file, or merge the counts by hand.
- Optional, to separate "many people touching it" from "one person iterating": `git log --since="12 months ago" --format='%an' -- <file> | sort -u | wc -l`.

On Windows PowerShell without `grep`/`uniq`, pipe `git log` into `Group-Object | Sort-Object Count -Descending`.

## 2. Measure complexity

Preferred, in order:
1. **ey-code-health-scan** output (cyclomatic complexity per function, length, duplication), if installed.
2. A language tool already in the repo: `lizard` (many languages), `radon cc -s` (Python), ESLint `complexity` rule (JS/TS), PMD `CyclomaticComplexity` / Salesforce Code Analyzer (Apex, Java), SonarQube metrics if the project has them.
3. A manual proxy when no tool exists: count decision points (`if`, `else if`, `for`, `while`, `case`, `catch`, `&&`, `||`, `?:`) per function, plus 1. Record the longest function and the maximum nesting depth too; deep nesting is often the real readability problem.

Use the **file's worst function** (max CC) or the **sum of CC above 10** as the file score. Averages hide the one 200-line method.

## 3. Combine

For each file in both lists:

```
hotspot score = normalised complexity × normalised churn
normalised x  = x / max(x across candidate files)     (gives 0..1)
```

Then sort descending. Plot (or tabulate) in four quadrants:

| | Low churn | High churn |
|---|---|---|
| **High complexity** | Leave alone unless a feature is about to land here. Note as latent debt. | **Refactor first.** Highest return. |
| **Low complexity** | Ignore. | Usually fine (config, wiring). Check for duplication across siblings. |

## 4. Sanity-check the top five

Before proposing work, open each of the top five and confirm:
- It is hand-written source, not generated, vendored or test fixture data.
- The churn is real work, not mass reformatting or a rename commit. Check with `git log --oneline -- <file> | head -20`.
- There is a covering test (see the SKILL guardrail). If not, the first step in the plan is characterisation tests.
- The upcoming backlog touches it. Hotspots on the path of the next feature give the fastest payback.

## 5. Record it

Put the ranked table in the report's *Hotspots* section:

| Rank | File | Max CC | Long functions | Commits (12 mo) | Score | Covered? | Decision |
|---|---|---|---|---|---|---|---|
| 1 | `src/orders/OrderService.java` | 34 | 3 | 41 | 1.00 | partial | Refactor (plan steps 1–4) |
| 2 | `src/pricing/Discounts.ts` | 22 | 1 | 28 | 0.44 | yes | Refactor (step 5) |
| 3 | `src/legacy/Batch.java` | 48 | 6 | 2 | 0.07 | no | Leave; latent debt |

## Thresholds (defaults when the profile gives none)

| Metric | Watch | Act |
|---|---|---|
| Cyclomatic complexity per function | > 10 | > 20 |
| Function length (lines) | > 40 | > 60 |
| File length (lines) | > 400 | > 500 |
| Nesting depth | > 3 | > 4 |
| Duplicated block | ≥ 6 lines, 2 copies | ≥ 6 lines, 3+ copies |
