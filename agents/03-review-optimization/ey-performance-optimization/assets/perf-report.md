# Performance report: <topic>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Symptom | <as reported: "GET /orders times out at month end"> |
| Metric and target | <p95 latency of GET /orders < 300 ms at 50 rps> |
| Environment | <local / test / sandbox; data volume; hardware> |
| Measurement method | <tool + exact command, e.g. `k6 run --vus 50 --duration 2m orders.js`> |
| Runs per measurement | <3, median reported> |
| **Result** | **Target met / Improved, target not met / No improvement** |

## Summary
<2–4 sentences: root cause, the change that fixed it, the before/after headline number, and any trade-off.>

## Before / after

| Metric | Before (median) | After (median) | Change |
|---|---|---|---|
| p95 latency | 2,400 ms | 210 ms | −91% |
| Queries per request | 102 | 3 | −99 |
| CPU time (Apex) | 9,800 ms | 1,100 ms | −89% |
| Peak heap | 1.8 GB | 600 MB | −67% |

<!-- keep only the metrics that apply -->

## Evidence
- Baseline profile / plan / log: <file path or summary of the top frames, plan nodes or LIMIT_USAGE block>
- After profile / plan / log: <same>

## Hypotheses

| # | Hypothesis | Expected gain | Effort / risk | Outcome |
|---|---|---|---|---|
| H1 | N+1 loading order lines (one query per order) | Large | Low | Confirmed, fixed |
| H2 | Missing index on `orders.customer_id` | Medium | Low (migration) | Confirmed, fixed |
| H3 | JSON serialisation cost | Small | Medium | Rejected (2% of CPU) |

## Changes kept

| # | Change | Files | Metric impact | Tests |
|---|---|---|---|---|
| 1 | Fetch order lines with one join query | `path/to/Repository` | 102 → 3 queries | pass |
| 2 | Add index (migration `V42__orders_customer_idx`) | `path/to/migration` | Seq scan → index scan | pass |

## Changes tried and reverted
- <change, measured effect, why reverted>

## Trade-offs and risks
- <cache invalidation rule and bounds / write cost of new index / async error handling / migration lock time>

## Follow-ups
- <next hypothesis if target not met, monitoring to add, regression test that locks in the query count or limit usage>
