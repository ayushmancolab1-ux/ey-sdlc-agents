# Refactoring report: <area>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Scope | <files / module / "top N hotspots"> |
| Goal | <remove duplication / reduce complexity / prepare for STORY-ID> |
| Baseline tests | `<test command>`: N passed, 0 failed (before) |
| Final tests | `<test command>`: N passed, 0 failed (after) |
| Characterisation tests added | <count and files, or "none needed"> |
| Metrics source | <ey-code-health-scan / lizard / manual count> |

## Summary
<2–4 sentences: what was refactored, the main improvement, anything deliberately left alone.>

## Before / after metrics

| Metric | Before | After | Change |
|---|---|---|---|
| Max cyclomatic complexity (target) | 34 | 12 | −22 |
| Functions with CC > 10 | 5 | 1 | −4 |
| Longest function (lines) | 180 | 45 | −135 |
| Duplicated blocks (≥ 6 lines) | 4 | 0 | −4 |
| Target file length (lines) | 620 | 410 | −210 |
| Line coverage of target | 58% | 81% | +23 pts |

## Hotspots

| Rank | File | Max CC | Commits (window) | Score | Covered? | Decision |
|---|---|---|---|---|---|---|
| 1 | `path/to/file` | 0 | 0 | 0.00 | yes / partial / no | Refactor / Leave |

## Steps applied

| # | Refactoring | Smell removed | Files | Tests after step |
|---|---|---|---|---|
| 1 | Characterisation tests for `<unit>` | No safety net | `path/to/Test` | pass |
| 2 | Extract Method `<name>` from `<method>` | Long method | `path/to/file` | pass |
| 3 | Replace nested conditional with guard clauses | Arrow code | `path/to/file` | pass |

<!-- one row per step; note any step reverted and why -->

## Behaviour preserved
- Public interfaces changed: <none / list, with user agreement>
- Existing tests modified: <none> (if any, explain why each change does not alter behaviour)
- Known oddities pinned by characterisation tests: <list, to raise with ey-defect-resolution if they are bugs>

## Not done (and why)
- <hotspot or smell left alone, with reason: low churn, no tests, needs API change, out of scope>

## Follow-ups
- <suggested next refactors, bugs spotted for ey-defect-resolution, dead-code candidates needing confirmation>
