# Rollout plan: <service> <version>

| Field | Value |
|---|---|
| Release | <version>, commit <sha> |
| Environment | production (<region / org>) |
| Window | <date, start-end, timezone> |
| Change request | <ID from ey-change-management, if any> |
| Rollout lead | <role> |
| Rollback decision owner | <role> |

## 1. Change characterisation
- Components: …
- Risk class: stateless / config / schema / data backfill / contract / infrastructure
- Can old and new versions run side by side? yes / no, because …

## 2. Strategy
- Chosen: rolling / blue-green / canary / feature flag / combination
- Why: …
- Rejected: <strategy> because …

## 3. Database compatibility window
| Step | Release | Reversible | Notes |
|---|---|---|---|
| Expand | | | |
| Migrate / backfill | | | |
| Contract | | | |

## 4. Rollout steps
| # | Traffic or instances | Bake time | Health checks to pass | Watcher |
|---|---|---|---|---|
| 1 | 5% | 30 min | | |
| 2 | 25% | 30 min | | |
| 3 | 100% | 60 min | | |

## 5. Rollback triggers
| Signal | Threshold vs baseline | Window | Automatic or manual |
|---|---|---|---|

## 6. Rollback plan
| Component | Steps | Expected duration | Data handling | Verification |
|---|---|---|---|---|

Irreversible steps and forward-fix plan: …

## 7. Rehearsal
- Environment: …
- Date and result: not run / passed / failed (evidence: …)

## 8. Gate
| Date-time | Reply (verbatim) | By |
|---|---|---|
