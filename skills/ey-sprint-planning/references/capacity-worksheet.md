> **REPLACE WITH EY OFFICIAL**: industry-default content until EY's official delivery guidance is supplied.

# Capacity worksheet

## Capacity in person-days
| Member (role) | Sprint days | Leave / holidays | Ceremonies & support | Available days | Focus factor | Capacity |
|---|---|---|---|---|---|---|
| Dev 1 | 10 | 1 | 1.5 | 7.5 | 0.7 | 5.25 |
| **Team total** | | | | | | **sum** |

- **Ceremonies & support**: planning, review, retro, refinement and stand-ups (about 10-15% of a sprint), plus any support or on-call rota days.
- **Focus factor**: share of available time spent on sprint backlog work. Defaults when there is no history: 0.6 for a new team, 0.7 for an established team, 0.8 for a stable team with little interruption. Replace with the team's measured value as soon as it exists.
- Use role names, not personal names, if the plan will be shared outside the team.

## From capacity to velocity
1. Normal-sprint capacity = capacity of a sprint with nobody on leave.
2. Capacity ratio = this sprint's capacity / normal-sprint capacity.
3. Planned velocity range = (lowest recent velocity × ratio) to (average recent velocity × ratio).
4. Commit to the lower end. Items between the lower and upper end become **stretch**.

Example: average 40, lowest 34, ratio 0.8 → planned range 27-32 points. Commit about 27, stretch up to 32.

## Carry-over rules
- Re-estimate the remaining work only; don't keep the original size.
- Ask whether the item still fits the new sprint goal. If not, return it to the backlog.
- If an item has rolled over twice, flag it: it is probably too big, blocked or unclear. Split it or raise a RAID issue.
- Record each decision (kept, returned, split) in the plan.

## Sprint plan template
```markdown
# Sprint <number> plan (<start> to <end>)
Status: Proposed | Committed on <date>

## Sprint goal
<one sentence: the outcome for users or the business>

## Capacity
<capacity table>
Planned velocity: <lower>-<upper> points (basis: last <n> sprints <values>, capacity ratio <r>)

## Commitment
| Rank | ID | Title | Size | Depends on | Notes |
|---|---|---|---|---|---|
Total committed: <points>

## Stretch
| ID | Title | Size |
|---|---|---|

## Carry-over decisions
| ID | Remaining size | Decision | Reason |
|---|---|---|---|

## Risks and dependencies
- <item> (RAID ref)
```
