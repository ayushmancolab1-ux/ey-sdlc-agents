# Strategy selection guide

## Choosing a pattern

| Strategy | Use when | Needs | Avoid when |
|---|---|---|---|
| **Rolling** | Stateless service, low-risk change, old and new versions compatible | Readiness probes, `maxUnavailable` / `maxSurge` set, enough spare capacity | Versions can't coexist; you need instant full rollback |
| **Blue/green** | You need a fast, whole-release switch and switch-back | Two full environments or slots, a router or swap mechanism, shared data compatible with both | Capacity doubling is unaffordable; schema isn't backward compatible |
| **Canary** | High-traffic service where real-user metrics can judge the release | Traffic splitting (mesh, ingress, load balancer), per-version metrics, automated analysis or a watcher | Low traffic (canary never gets a signal), sticky sessions without routing support |
| **Feature flag / dark launch** | Behaviour change you want to separate from deploy; gradual exposure by cohort | A flag service or config toggle, flag cleanup plan, both code paths tested | Schema or infrastructure changes (flags don't roll those back) |
| **Recreate (downtime)** | Only when a maintenance window is agreed and nothing else fits | Communication plan, window in the change request | Any customer-facing service with an availability SLO |

Combine where sensible: blue/green for infrastructure with flags for behaviour, or canary with a kill-switch flag.

## Platform mapping
- **Kubernetes**: rolling via Deployment; canary/blue-green via Argo Rollouts or Flagger with analysis templates; service mesh or ingress weights for traffic.
- **Azure App Service**: deployment slots with swap and swap-back; traffic routing percentage for canary.
- **AWS**: CodeDeploy (ECS/Lambda) canary and linear configurations with CloudWatch alarm rollback; ALB weighted target groups.
- **Salesforce**: no traffic split; use validated quick deploy, permission-set or custom-metadata toggles, and a destructive-changes rollback package prepared in advance.
- **Serverless functions**: weighted aliases with alarm-based rollback.

## Rollback triggers (starting points)
Compare to the previous version's baseline over the same window, not to an absolute guess.

| Signal | Example trigger | Window |
|---|---|---|
| Error rate | Canary 5xx rate > 2x baseline and > 1% | 5 min |
| Latency | p95 > baseline + 20% | 10 min |
| Saturation | CPU or memory > 85%, or pod restarts > 0 | 5 min |
| Business KPI | Checkout or login success < baseline - 2 points | 15 min |
| Health | Readiness failures, crash loops, failed synthetic journey | Immediate |

## Database compatibility window (expand / contract)
1. **Expand** (release N): add new tables, nullable columns or new indexes. Old code ignores them.
2. **Migrate** (release N): code writes both shapes or backfills in batches; reads tolerate both.
3. **Switch** (release N+1): code reads the new shape only.
4. **Contract** (release N+2 or later): drop old columns once no running version or rollback target uses them.
A rollback target must always be compatible with the current schema. If it isn't, the plan needs a forward-fix and says so.
