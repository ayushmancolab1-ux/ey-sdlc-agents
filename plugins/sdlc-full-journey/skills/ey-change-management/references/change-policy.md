# Change policy (defaults)

> **REPLACE WITH EY OFFICIAL**: industry-default content until EY's or the client's official change management policy is supplied. Project rules in `.ey-agents/standards/` win over this file.

## Change types

| Type | Criteria | Approval | Lead time |
|---|---|---|---|
| **Standard** | Matches a pre-approved change model; low risk; documented, repeatable procedure; tested backout | Pre-approved; logged only | None beyond the model's own |
| **Normal** | Anything that isn't standard or emergency | Change manager (minor) or CAB (significant, major) | Minor: 2 working days. Significant/major: next CAB, submitted 5 working days ahead |
| **Emergency** | Restores service or closes an actively exploited or critical vulnerability; can't wait for the next CAB | Emergency CAB (ECAB) or delegated approver; retrospective review at next CAB | As fast as safely possible |

## Risk matrix

Score = likelihood x impact. Category: 1-4 Low (minor), 5-9 Medium (significant), 10-25 High (major).

| Likelihood | Meaning |
|---|---|
| 1 Rare | Repeat of a proven change with a rehearsed backout |
| 2 Unlikely | Similar changes have succeeded; tested in a production-like environment |
| 3 Possible | New kind of change for this service, or testing was partial |
| 4 Likely | Untested in a production-like environment, or past similar changes failed |
| 5 Almost certain | Known issues accepted to meet a deadline |

| Impact | Meaning |
|---|---|
| 1 | No user-visible effect; single non-critical component |
| 2 | Brief degradation for some users; workaround exists |
| 3 | Outage of a non-critical service or degradation of a critical one |
| 4 | Outage of a critical service for some users or regions |
| 5 | Outage of a critical service for all users, data loss, or regulatory exposure |

Raise likelihood by one for: first time this kind of change is made, no rehearsed backout, change touches shared infrastructure, change outside business hours with reduced support. Lower it by one only for controls that exist and are evidenced: rehearsed rollback, canary with automated rollback, feature flag kill switch.

## Freeze periods
- Company-wide freezes (for example financial year-end, peak trading) are listed in the change calendar; record the source you checked.
- During a freeze only emergency changes, or normal changes with a named exception approver, may proceed.

## Required sections for a normal change
Description and business reason; services and CIs affected; classification and risk score; schedule and conflict check; implementation plan; test plan and evidence; backout plan with trigger and duration; communications; implementer and approver roles.

## Becoming a standard change
A normal change can be proposed as a standard change model after three successful implementations with no incidents, a documented procedure and a rehearsed backout.
