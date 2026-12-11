# Technical debt register: <system or repo>

| Field | Value |
|---|---|
| Last assessed | YYYY-MM-DD |
| Scope | <repo, modules> |
| History window | <e.g. last 12 months> |
| Evidence used | <toolkit reports, git history, manual review> |
| Scale changes | <none, or what was recalibrated> |

## Hotspots (churn × complexity)

| Rank | File | Commits | Complexity | Bug-fix commits | Authors | Score |
|---|---|---|---|---|---|---|
| 1 | `src/...` | 48 | 112 | 9 | 2 | 0.91 |

## Register

| ID | Title | Type | Location | Evidence | Interest | Principal (band, days) | Risk | Confidence | Priority | Owner role | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TD-1 | <short title> | Code | `src/pricing/` | <metric or report link> | 4 | 3 (5–8 d) | 3 | High | 4.7 | Pricing team lead | Open |

Status values: Open, Planned (with sprint or release), In progress, Done (with the exit check result), Accepted (consciously kept, with the reason and a review date).

## Not assessed
- <areas and why: generated code, vendored code, no history>

---

# Paydown plan: <date>

## Recommended capacity
<e.g. 15% of each sprint for the next three sprints, and why.>

## Quick wins (this sprint)
| ID | Increment | Exit check |
|---|---|---|

## Hotspot paydown (next 2–3 sprints)
| ID | Increment | Sprint | Exit check (measurable) |
|---|---|---|---|
| TD-1 | Extract discount rules from `PricingService` into a strategy | Sprint +1 | Max complexity of `PricingService` under 20; existing tests green |

## Larger items needing a decision
| ID | Options | Cost of waiting | Decision needed from |
|---|---|---|---|
