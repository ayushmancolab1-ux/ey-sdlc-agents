> **REPLACE WITH EY OFFICIAL**: industry-default content until EY's official risk management standard is supplied.

# RAID guide

## Definitions
| Type | Definition | Test | Typical response |
|---|---|---|---|
| Risk | An uncertain event that would affect scope, time, cost or quality if it happened | "Might this happen?" | Avoid, reduce, transfer, accept |
| Assumption | Something the plan treats as true without proof | "Are we relying on this without confirmation?" | Validate by a date; becomes a risk or issue if false |
| Issue | Something that has happened and is affecting the project now | "Is this hurting us today?" | Action plan with owner and date |
| Dependency | Something the project needs from outside the team (another team, vendor, decision, environment) | "Are we waiting on someone else?" | Agreed date and contact; track weekly |

Write risks in cause-event-effect form: *Because the vendor sandbox is shared (cause), test data may be overwritten (event), which would delay integration testing by a week (effect).*

## Scoring
| Score | Likelihood | Impact |
|---|---|---|
| 1 | Rare (<10%) | Negligible: absorbed within the sprint |
| 2 | Unlikely (10-30%) | Minor: small slip, no milestone affected |
| 3 | Possible (30-50%) | Moderate: milestone at risk or noticeable cost |
| 4 | Likely (50-80%) | Major: milestone missed, scope cut or budget overrun |
| 5 | Almost certain (>80%) | Severe: project goal, compliance or client commitment at risk |

Score = likelihood × impact (1-25). Issues use likelihood 5.

| Score | Rating | Review cadence | Escalation |
|---|---|---|---|
| 15-25 | High | Weekly | Escalate to the project lead or steering group within 2 working days |
| 8-14 | Medium | Every two weeks | Raise at the next project lead review |
| 1-7 | Low | Monthly | Team level |

Also escalate: any entry overdue on its due date, any entry without an owner, and any dependency without an agreed date within 4 weeks of need.

## Statuses
`Open` → `In progress` → `Closed` (with closing note). Risks can also be `Occurred` (link to the new issue). Assumptions can be `Validated` or `Invalid` (link to the new risk or issue).

## Markdown log layout
```markdown
# RAID log: <project>
Last reviewed: <yyyy-mm-dd>

## Risks
| ID | Title | Cause-event-effect | L | I | Score | Response | Owner | Next review | Status | Links |
|---|---|---|---|---|---|---|---|---|---|---|

## Assumptions
| ID | Assumption | Impact if false | Validation step | Owner | Validate by | Status |
|---|---|---|---|---|---|---|

## Issues
| ID | Title | Description | I | Action plan | Owner | Due | Status | Links |
|---|---|---|---|---|---|---|---|---|

## Dependencies
| ID | We need | From (team/vendor) | Needed by | Agreed date | Contact role | Owner | Status |
|---|---|---|---|---|---|---|---|

## Escalations
| ID | Reason | Escalate to | Drafted message |
|---|---|---|---|

## Change notes
- <yyyy-mm-dd>: added R-004, closed I-002 (resolved by ...)
```

## CSV header
```csv
id,type,title,description,likelihood,impact,score,response,owner,raised,due,status,links,escalation
```
