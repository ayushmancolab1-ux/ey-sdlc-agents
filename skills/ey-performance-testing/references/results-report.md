# Performance test results: <scope> (<test type>)

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Build / version | <commit or release> |
| Environment | <name, size relative to production, data volume> |
| Tool | <k6 / JMeter / Gatling / Locust and version> |
| Workload model | <journeys and mix, arrival rate, think time> |
| Profile | <ramp, hold, duration> |
| Result | **Pass** / **Fail** |

## Thresholds

| Threshold | Target | Measured | Result |
|---|---|---|---|
| Checkout p95 | < 400 ms | 352 ms | Pass |
| Checkout p99 | < 800 ms | 910 ms | Fail |
| Error rate | < 0.1% | 0.04% | Pass |
| Throughput | ≥ 47.5 req/s | 49.8 req/s | Pass |

## Results by endpoint

| Endpoint (tag) | Requests | p50 | p95 | p99 | Max | Errors |
|---|---|---|---|---|---|---|

## Behaviour over time
<Describe latency and error rate over the run, and the time or load where they changed. Attach or link the charts.>

## Server-side observations
| Resource | Peak | Notes |
|---|---|---|
| App CPU | | |
| App memory / GC | | |
| DB connections / pool wait | | |
| DB CPU, slow queries | | |

## Likely bottleneck
<What, the evidence, and the confidence. Hand to ey-performance-optimization.>

## Caveats
<Environment differences from production, data volume, shared-environment noise, anything that limits the result.>

## Next steps
| Action | Owner role | Rerun needed |
|---|---|---|
