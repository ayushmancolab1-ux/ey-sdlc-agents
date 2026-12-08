# Test design techniques

Use these to decide *which* cases to write before writing any. Most units need equivalence partitions plus boundary values; add decision tables for rule-heavy logic and state transitions for workflows.

## 1. Equivalence partitioning
Split every input into classes the code should treat the same way, then pick one representative per class. Include the invalid classes: they are where defects hide.

**Example: `age` for an insurance quote (valid 18–75).**

| Partition | Representative | Expected |
|---|---|---|
| Below minimum (invalid) | 10 | Rejected: "too young" |
| Valid | 40 | Quote returned |
| Above maximum (invalid) | 90 | Rejected: "too old" |
| Not a number / missing (invalid) | `null`, `"abc"` | Validation error |

Partition each input independently. For several inputs, combine valid representatives in one test and vary only one invalid input per negative test, so the failing input is obvious.

Partitions to consider for most inputs:
- **Strings:** empty, whitespace only, normal, maximum length, over maximum, unicode and emoji, injection characters (`'`, `<`, `;`).
- **Numbers:** negative, zero, positive, maximum, decimal precision, `NaN` or `null`.
- **Collections:** empty, one item, many items, duplicates, over the page or batch size (200 for Apex triggers).
- **Dates:** past, today, future, leap day, month end, daylight-saving change, different time zone.
- **Identity:** anonymous, owner, another user, admin, a user without the permission.

## 2. Boundary value analysis
Defects cluster at the edges of partitions. For each boundary, test the value on it and the values just either side.

**Example: discount applies when `amount >= 100.00` (two decimal places).**

| Value | Why | Expected |
|---|---|---|
| 99.99 | Just below | No discount |
| 100.00 | On the boundary | Discount |
| 100.01 | Just above | Discount |

Also check the implicit boundaries: `0`, `-1`, empty collection, maximum integer or field length, the last page of a paginated list, and the 200-record and governor limits in Apex. If `>=` vs `>` is ambiguous in the acceptance criteria, write the boundary test and flag the ambiguity to the story owner rather than guessing.

## 3. Decision tables
Use when the outcome depends on a combination of conditions. List conditions as rows, then one column per rule. Each column becomes one test (collapse columns where a condition doesn't matter, marked `-`).

**Example: free shipping.**

| Conditions / rules | R1 | R2 | R3 | R4 |
|---|---|---|---|---|
| Member? | Y | Y | N | N |
| Basket ≥ 50? | Y | N | Y | N |
| Promo code valid? | - | Y | Y | N |
| **Free shipping** | **Yes** | **Yes** | **Yes** | **No** |

Four tests, not eight. A missing column means a combination the requirements didn't cover: raise it as a question.

In code, decision tables map directly onto parameterised tests (`@CsvSource`, `@pytest.mark.parametrize`, `it.each`, `[InlineData]`).

## 4. State transition testing
Use for anything with a lifecycle: orders, approvals, cases, subscriptions, sessions.

**Example: order lifecycle.**

```
Draft --submit--> Submitted --approve--> Approved --ship--> Shipped
  |                  |  \--reject--> Rejected
  \--cancel--> Cancelled <--cancel--/
```

| From | Event | To | Test |
|---|---|---|---|
| Draft | submit | Submitted | valid transition |
| Submitted | approve | Approved | valid transition |
| Submitted | reject | Rejected | valid transition |
| Approved | ship | Shipped | valid transition |
| Draft, Submitted | cancel | Cancelled | valid transition (two tests or one parameterised) |
| Shipped | cancel | Shipped (error) | **invalid transition must be refused** |
| Draft | ship | Draft (error) | **invalid transition must be refused** |

Cover every valid transition once (0-switch coverage), then the invalid transitions that matter for the business (refunds, shipping, approvals). Also assert the side effects of each transition: events published, emails queued, audit fields set.

## 5. Error guessing and risk-based selection
After the systematic techniques, add cases from experience:
- Concurrency: two users editing the same record, a double-submitted form, a retried message.
- Idempotency: the same request or event processed twice.
- Partial failure: the second of three writes fails. Is the first rolled back?
- External dependency slow, down, or returning malformed data.
- Permissions: the endpoint or Apex method called by a user who shouldn't see the data.
- Salesforce: trigger recursion, mixed DML, a record locked by another transaction, a user without FLS on a field.

Rank cases by **likelihood × impact** when time is short. Money, security, data loss and regulatory rules come first.

## 6. From acceptance criteria to cases
For each criterion written as *Given / When / Then*:
1. The happy path as written → one test.
2. Each condition in *Given* negated → a negative test.
3. Each number or limit in the criterion → boundary tests.
4. Each role named or implied → an authorisation test.
5. What the criterion doesn't say (empty, duplicate, concurrent) → a question for the story owner, plus a test once answered.

Record the mapping in the test plan: `AC-1 → test names`. A criterion without a test is a visible gap, not a silent one.

## 7. Choosing the level

| Level | Use for | Typical tools |
|---|---|---|
| Unit | Pure logic, calculations, validation, mapping | JUnit, pytest, Jest/Vitest, xUnit/NUnit, Apex (service classes) |
| Integration | Database queries, HTTP controllers, messaging, triggers with DML | Spring slices + Testcontainers, `WebApplicationFactory`, FastAPI `TestClient`, Apex with DML |
| Functional / E2E | Critical user journeys, cross-component flows | Playwright, Gherkin |

Rule of thumb: many unit tests, some integration tests, few end-to-end tests. Don't test the same rule at every level; test it at the lowest level that can see it.
