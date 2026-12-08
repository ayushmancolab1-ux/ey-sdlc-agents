# Release <version>

| Field | Value |
|---|---|
| Date prepared | YYYY-MM-DD |
| Version | <x.y.z> |
| Range | `<previous tag>..<release commit>` (N commits) |
| Target environment | <production / staging / Salesforce org alias> |
| Planned window | <YYYY-MM-DD HH:MM–HH:MM TZ> |
| Change record | <ID or "not required"> |
| Stories in scope | <STORY-1, STORY-2, …> |
| **Recommended verdict** | **Go / Go with conditions / No-go** |
| Gate 4 decision | <pending / approved / changes requested> (see *Gate record*) |

## Summary
<2–4 sentences: what ships, the verdict and the reason, the top risk and its mitigation.>

| Pass | Fail | Waived | Unknown | Not applicable |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 |

## Readiness checklist

| ID | Item | Blocks | Status | Evidence |
|---|---|---|---|---|
| A2 | Story gate approved | Yes | Pass | `docs/sdlc/JOURNEY.md` (approved YYYY-MM-DD by <role>) |
| B1 | CI green on release commit | Yes | Pass | <CI run reference> |
| B4 | Coverage ≥ 80% | Yes | Fail | 76% (`docs/sdlc/test-runs/<date>.md`) |
| D1 | Migrations tested | Yes | Unknown | No evidence of a run on a production-like copy |

<!-- one row per applicable item from references/readiness-checklist.md -->

### Conditions and waivers

| ID | Condition or waiver | Approver (named by user) | Owner | Due |
|---|---|---|---|---|
| | | | | |

## Release notes

### Highlights
- <one line per user-visible feature, with story ID>

### Features
- <description> (STORY-ID)

### Fixes
- <description> (DEFECT-ID)

### Breaking changes
- <what changes, who is affected, what they must do>

### Database and configuration changes
- <migration ID and effect; new configuration keys; flags>

### Known issues
- <issue, workaround, ticket>

## Deployment checklist

### Pre-deployment
- [ ] Change record approved and window confirmed (owner: <role>)
- [ ] Backup / restore point taken for <databases> and verified (owner: <role>)
- [ ] Configuration keys and secrets present in target (owner: <role>)
- [ ] Stakeholders and support notified (owner: <role>)

### Deployment steps (in order)

| # | Step | Owner | Expected duration | Verification |
|---|---|---|---|---|
| 1 | <apply migration V42> | <role> | <5 min> | <schema version = 42> |
| 2 | <deploy service artefact x.y.z> | <role> | <10 min> | <health endpoint reports x.y.z> |

### Post-deployment
- [ ] Smoke tests: <list>
- [ ] Monitor error rate and latency for 30 minutes against baseline (owner: <role>)
- [ ] Confirm feature flags set as planned
- [ ] Announce completion

## Rollback plan

| Field | Value |
|---|---|
| Triggers | <e.g. 5xx > 2% for 10 min; failed smoke test on checkout> |
| Decision owner | <role> |
| Decide within | <e.g. 30 minutes of trigger> |

| # | Component | Rollback step | Data handling | Verification |
|---|---|---|---|---|
| 1 | <service> | <redeploy previous artefact x.y.(z-1)> | <none> | <health endpoint reports previous version> |
| 2 | <database> | <down-migration V42 / restore backup / forward-fix> | <expected data loss window or "none"> | <schema version = 41> |

Communication on rollback: <who is told, channel>

## Open risks

| Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|
| | | | | |

## Gate record (Gate 4, Release)
- Gate pack presented: YYYY-MM-DD HH:MM
- Decision (verbatim): "<reply>"
- Decided by: <name or role as stated by the user>
- Timestamp: YYYY-MM-DD HH:MM TZ
