# Severity matrix

> **REPLACE WITH EY OFFICIAL**: industry-default content until EY's or the client's official incident severity definitions are supplied. Project rules in `.ey-agents/standards/` win over this file.

Classify by user and business impact now, not by suspected cause. Re-assess at every update; record each change and why.

| Severity | Impact | Examples | Response | Update cadence |
|---|---|---|---|---|
| **SEV1** Critical | Critical service down or unusable for most users; data loss or corruption; security or regulatory exposure | Checkout down for all users; payments double-charging | Incident commander now, all hands, leadership informed | Every 30 min |
| **SEV2** Major | Critical service degraded, or down for a subset of users/regions; no workaround | Login fails for one region; p95 latency 5x normal | Incident commander, on-call plus service owners | Every 60 min |
| **SEV3** Minor | Non-critical feature broken, or degradation with a workaround | Report export fails; search slow but working | On-call during business hours | Daily or on change |
| **SEV4** Low | Cosmetic or internal-only issue; no user impact | Admin dashboard typo; noisy alert | Normal backlog | None |

## Blast radius questions
- Which user journeys fail? Which still work?
- How many users, tenants or transactions per minute are affected? Is it growing?
- Which regions, environments and clients (web, mobile, API partners)?
- Which upstream dependencies and downstream consumers are involved?
- Is data being written incorrectly (worse than unavailable)?

## Escalate one level when
- Impact is growing after 30 minutes with no mitigation.
- Data integrity, security or a regulatory obligation is involved.
- A contractual SLA breach is likely within the next update period.

## Roles
- **Incident commander**: owns decisions and approves mitigations; doesn't debug.
- **Operations lead**: runs diagnostics and approved actions.
- **Communications lead**: posts updates on the cadence above.
- **Scribe**: keeps the UTC timeline. This agent can draft it; a human confirms it.
