# Change request: <title>

| Field | Value |
|---|---|
| Change ID | <from change tool, or TBD> |
| Type | standard / normal / emergency |
| Risk | <score> (<Low / Medium / High>) |
| Requested window | <date, start-end, timezone> |
| Services / CIs | |
| Environment | |
| Implementer (role) | |
| Change owner (role) | |

## 1. Description and reason
<What changes, why, and what happens if it isn't made.>

## 2. Classification rationale
<Why this type; for emergency, why it can't wait for the next CAB.>

## 3. Impact
| Area | Impact |
|---|---|
| Users and regions | |
| Expected downtime or degradation | |
| Dependent systems and teams | |
| Data, security and compliance | |

## 4. Risk assessment
Likelihood <n> x impact <n> = <score>.

| Risk | Mitigation | Evidence |
|---|---|---|

## 5. Schedule check
- Change calendar checked: <source, date>
- Freeze periods: none / <period, exception approver role>
- Conflicting changes: none / <change IDs>

## 6. Implementation, test and backout
- Implementation plan: <link to rollout plan>
- Test evidence: <link to release document / test run>
- Backout plan: <link>; trigger: …; expected duration: …

## 7. Communications
| Message | Audience | Channel | Send time | Status |
|---|---|---|---|---|
| Advance notice | | | T-3 days | draft |
| Start | | | T-0 | draft |
| Complete / backed out | | | T+end | draft |

### Advance notice (draft)
Subject: Planned maintenance for <service> on <date>
On <date> between <start> and <end> (<timezone>) we will <change in user terms>. You may notice <expected effect>. No action is needed. Contact <support channel> with questions.

### Completion (draft)
Subject: Completed: maintenance for <service>
The planned change to <service> finished at <time>. <Any user-visible difference.> Report problems to <support channel>.

## 8. Gate and approvals
| Date-time | Step | Reply or outcome (verbatim) | By (role) |
|---|---|---|---|

## 9. Post-implementation review
- Outcome: successful / successful with issues / backed out / failed
- Deviations from plan:
- Incidents caused: none / <incident IDs>
- Candidate for a standard change model: yes / no, because …
