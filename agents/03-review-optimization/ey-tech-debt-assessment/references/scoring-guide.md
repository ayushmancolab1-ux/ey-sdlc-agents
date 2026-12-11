# Tech debt scoring guide

Use these scales so registers are comparable between teams and over time. Teams may recalibrate the scales; note any change at the top of the register.

## Debt types

| Type | Examples | Typical evidence |
|---|---|---|
| Code | High complexity, duplication, god classes, dead code | Complexity and duplication reports, dead-code report |
| Design / architecture | Wrong boundaries, cyclic dependencies, shared database between services | Import graph, change coupling (files that always change together) |
| Test | Missing tests in hotspots, slow or flaky suites, skipped tests | Coverage gaps, skipped-test count, flaky-test report |
| Dependency / platform | End-of-life runtime or framework, major versions behind | Manifests, dependency audit |
| Build / delivery | Manual release steps, long builds, no environment parity | Pipeline duration, runbooks with manual steps |
| Documentation / knowledge | One person knows an area, missing setup docs | Bus factor from git authorship, onboarding time |
| Security | Known weak patterns not yet fixed | Security scan backlog (reference it, don't duplicate it) |

## Interest (ongoing cost), 1–5
1. Rarely touched; no observed cost.
2. Occasional friction; under a day per quarter.
3. Slows most changes in the area; a few days per quarter, or occasional defects.
4. A regular source of defects or delays; a week or more per quarter.
5. Blocks planned work, causes incidents, or breaches policy.

Hotspot data informs interest: high churn × high complexity usually means interest 4–5.

## Principal (effort to fix), 1–5
1. Under a day.
2. Up to three days.
3. Up to two weeks.
4. Up to a quarter for one team.
5. Larger than a quarter or needs several teams.

Record principal as a range in days as well as the band.

## Risk if left, 1–5
1. Cosmetic.
2. Slows delivery only.
3. Likely defects in a business-relevant path.
4. Likely incident, data issue, audit finding or end-of-support within a year.
5. Active security exposure or end-of-support already passed.

## Confidence
High (measured), Medium (partly measured), Low (judgement only). Low-confidence items can't rank in the top five without a note saying what would confirm them.

## Priority score

```
priority = (interest × 2 + risk × 2) / principal
```

Interest and risk are weighted equally and divided by principal, so cheap fixes to costly problems rise to the top. Break ties by alignment with the team's stated goal.

## Hotspot calculation
1. Churn: number of commits touching the file in the window (exclude merges, formatting-only and generated files).
2. Complexity: total or maximum cyclomatic/cognitive complexity from the code-health report; fall back to non-blank lines of code.
3. Normalise each to 0–1 across the files in scope and multiply. Report the top ten with both raw numbers.
4. Add bug-fix commit count and number of distinct authors as context columns.
