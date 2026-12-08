# Change summary: <story ID> <story title>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Story / design | <link to docs/sdlc/requirements/... and docs/sdlc/design/...> |
| Branch | <branch name> |
| Stack | <languages and frameworks from the profile, or "inferred: ..."> |
| Patterns followed | <nearest existing example, e.g. `src/orders/OrderService.java`> |
| Build / tests run | <command(s) and result, or "not run: reason"> |

## Scope
- **In scope:** <bullets restated from the story>
- **Out of scope:** <bullets>

## Acceptance criteria

| # | Criterion | Status | Evidence (test or run) |
|---|---|---|---|
| AC1 | <Given / When / Then summary> | Done / Partial / Not verified | `OrderServiceTest.approvesWithinLimit` |
| AC2 | | | |

Status meanings: **Done** = a passing test or run proves it. **Partial** = some scenarios covered; say which are missing. **Not verified** = code written but no passing evidence yet.

## Files changed

| File | Change | Purpose |
|---|---|---|
| `src/.../CreditLimitService.java` | added | Applies the credit-limit rule |
| `src/test/.../CreditLimitServiceTest.java` | added | Unit tests for AC1–AC3 |

## Tests
- New tests: <count> (<happy> happy, <edge> edge, <negative> negative)
- Result: <N passed, M failed, or "not run">
- Coverage of changed code: <percentage if known, otherwise "not measured">

## Deviations from the design
- <what differs, why, and whether the designer needs to confirm; or "None">

## New dependencies and configuration
- Dependencies: <name@version, reason, approved by user; or "None">
- Configuration keys: <key, default, where to set it; or "None">

## Follow-ups
- <issues noticed outside scope, tech debt, missing tests; or "None">

## Next step
Hand to **ey-code-review** for the code gate review.
