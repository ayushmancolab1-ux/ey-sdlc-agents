# SLOs and burn-rate alerting

> **REPLACE WITH EY OFFICIAL**: industry-default targets and thresholds until EY's or the client's official SLO and alerting standards are supplied.

## Defining an SLI
An SLI is good events / valid events for one user journey, measured as close to the user as practical (load balancer or gateway beats application, synthetic checks fill gaps).

| Journey type | SLI | Good event |
|---|---|---|
| Request/response | Availability | Response status not 5xx (and not a 429 caused by us) |
| Request/response | Latency | Response faster than the threshold, for example 300 ms |
| Pipeline / batch | Freshness | Data updated within N minutes |
| Pipeline / batch | Correctness | Records processed without error |
| Queue consumer | Processing latency | Message processed within N seconds of enqueue |

## Choosing a target
- Start from what users need and what the service achieved over the last 30 days; don't promise more than the dependencies can deliver.
- Typical starting points: 99.9% availability and 99% of requests under the latency threshold over 30 days.
- Error budget = 1 - target. At 99.9% over 30 days the budget is about 43 minutes of full outage.
- Write an error-budget policy: what the team does when the budget is spent (for example pause feature releases for the service).

## Multi-window, multi-burn-rate alerts
Burn rate = observed error rate / (1 - SLO). A burn rate of 1 spends the budget exactly over the window.

| Severity | Burn rate | Long window | Short window | Budget spent at alert | Action |
|---|---|---|---|---|---|
| Page | 14.4 | 1 h | 5 min | 2% | Page on-call |
| Page | 6 | 6 h | 30 min | 5% | Page on-call |
| Ticket | 3 | 1 day | 2 h | 10% | Ticket, next business day |
| Ticket | 1 | 3 days | 6 h | 10% | Ticket, review in planning |

The alert fires only when both the long and short windows exceed the burn rate, so it resets quickly after recovery.

### Prometheus example (99.9% availability)
```yaml
- alert: CheckoutAvailabilityFastBurn
  expr: |
    (sum(rate(http_requests_total{route="/checkout",code=~"5.."}[1h])) / sum(rate(http_requests_total{route="/checkout"}[1h]))) > (14.4 * 0.001)
    and
    (sum(rate(http_requests_total{route="/checkout",code=~"5.."}[5m])) / sum(rate(http_requests_total{route="/checkout"}[5m]))) > (14.4 * 0.001)
  labels: { severity: page, team: checkout }
  annotations:
    summary: "Checkout is burning its availability error budget fast"
    runbook_url: "docs/sdlc/runbooks/checkout-availability-burn.md"
```

## Alert hygiene
- Page only for symptoms users feel (SLO burn) and for imminent hard limits (disk full in under 4 hours, certificate expiry in under 7 days).
- Cause-based signals (CPU, memory, single pod restarts) go to dashboards or tickets.
- Every alert names an owner and links a runbook; alerts nobody acts on are deleted or downgraded.
- Review paging volume monthly: more than two pages per on-call shift is a sign of noisy alerts.
