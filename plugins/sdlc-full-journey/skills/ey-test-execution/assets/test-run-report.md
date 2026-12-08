# Test run: <YYYY-MM-DD HH:MM> · <branch>

| Field | Value |
|---|---|
| Date / time | YYYY-MM-DD HH:MM (local) |
| Branch / commit | `<branch>` @ `<short sha>` |
| Trigger | <user request, pre-review check, gate evidence> |
| Scope | <Full suite / Impacted tests (ey-test-impact-select) / Named tests> |
| Environment | <local / container / scratch org `alias` / sandbox `alias`>: confirmed non-production |
| Raw results | `.ey-agents/reports/test-runs/<YYYYMMDD-HHMM>/` |
| **Result** | **Pass / Fail / Blocked** |

## Summary
<2–3 sentences: what ran, the outcome, the main problem if any, and the next action.>

## Results by suite

| Runner | Command | Tests | Passed | Failed | Errors | Skipped | Duration |
|---|---|---|---|---|---|---|---|
| Maven (JUnit 5) | `./mvnw -B test` | 0 | 0 | 0 | 0 | 0 | 0s |
| Vitest | `npx vitest run …` | 0 | 0 | 0 | 0 | 0 | 0s |
| **Total** | | **0** | **0** | **0** | **0** | **0** | **0s** |

## Failures (grouped by root cause)

### F1. <short root-cause title, e.g. "Discount not applied at threshold">
- **Type:** Assertion failure / Error (setup, compile, environment)
- **Tests affected (N):** `OrderServiceTest.applyDiscount_atThreshold`, …
- **Message:** `expected: 90.00 but was: 100.00`
- **Location:** `src/main/java/com/acme/OrderService.java:57` (code) · `src/test/java/com/acme/OrderServiceTest.java:31` (test)
- **Likely cause:** <one line; mark as a hypothesis>
- **Next action:** <hand to ey-defect-resolution / fix environment / ask the story owner>

<!-- repeat per failure group -->

## Suspected flaky tests

| Test | Evidence | Rerun outcome | Suggestion |
|---|---|---|---|
| `checkout.spec.ts › applies coupon` | Timeout waiting for selector | Passed 2/2 when rerun alone | Run ey-flaky-test-detector over several runs |

## Coverage

| Scope | Line | Branch | Threshold | Status |
|---|---|---|---|---|
| Overall | 0% | 0% | 80% | Below / Met |
| Changed files (vs `main`) | 0% | 0% | 80% | Below / Met |
| Apex org-wide (if applicable) | 0% | n/a | 75% deploy minimum | Below / Met |

Lowest-covered files in scope: <top 3–5 with %>, or "see ey-coverage-gap-report output".

## Skipped and not run
- <Tests skipped, with the reason given in code (`@Disabled("…")`, `it.skip`), and suites not run in this scope.>

## Next action
<One recommendation, e.g. "Pass F1 to ey-defect-resolution; rerun the full suite before the code gate.">
