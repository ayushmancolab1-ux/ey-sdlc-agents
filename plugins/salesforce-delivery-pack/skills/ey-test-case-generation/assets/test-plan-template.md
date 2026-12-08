# Test plan: <story ID or module>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Story / requirement | <STORY-12: title, link to docs/sdlc/requirements/…> |
| Code under test | `path/to/Class.ext`, `path/to/module/` |
| Frameworks | <JUnit 5 + Mockito / pytest / Vitest + Testing Library / xUnit / Playwright / Apex> |
| Coverage before | <line % / branch % from ey-coverage-gap-report, or "not measured"> |
| Coverage target | <profile testing.coverage_threshold, default 80%> |

## Scope
<What is tested and at which level. What is deliberately out of scope, and why.>

## Acceptance criteria → tests

| AC | Criterion (short) | Test(s) | Level | Status |
|---|---|---|---|---|
| AC-1 | <Given … When … Then …> | `DiscountServiceTest.applyDiscount_atThreshold_appliesTenPercent` | Unit | Added |
| AC-2 | <…> | `checkout.spec.ts › gold customer sees 10% off` | E2E | Added |
| AC-3 | <…> | none | | **Gap: <reason or open question>** |

## Test cases

| ID | Technique | Input / precondition | Expected result | Test name | Story tag |
|---|---|---|---|---|---|
| TC-01 | Boundary | amount = 99.99 | No discount | `applyDiscount_boundaries[99.99]` | STORY-12 |
| TC-02 | Boundary | amount = 100.00 | 10% off | `applyDiscount_boundaries[100.00]` | STORY-12 |
| TC-03 | Negative | order = null | `IllegalArgumentException` | `applyDiscount_nullOrder_throwsIllegalArgument` | STORY-12 |
| TC-04 | State transition | Shipped → cancel | Refused | `cancel_shippedOrder_isRejected` | STORY-12 |
| TC-05 | Bulk (Apex) | 200 records inserted | All processed, no limit exception | `applyDiscount_bulk200_staysWithinLimits` | STORY-12 |

<!-- Techniques: Partition, Boundary, Decision table, State transition, Negative, Permission, Bulk, Error guessing -->

## Mocks and test data
- **Mocked boundaries:** <RateClient (HTTP), Clock, …>
- **Test data:** <factory / fixtures / @TestSetup; synthetic only>

## Open questions and gaps
- <Ambiguity in an acceptance criterion, with the test written once it is answered.>
- <Code that couldn't be tested without a seam; the suggested refactor.>

## How to run
```
<narrowest command, e.g. mvn test -Dgroups=STORY-12 | pytest -m "story" -k discount | npx vitest run src/discount | sf apex run test --class-names DiscountServiceTest --result-format junit>
```
