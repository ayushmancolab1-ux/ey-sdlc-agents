> **REPLACE WITH EY OFFICIAL**: industry-default content until EY's official prioritisation guidance is supplied.

# WSJF and MoSCoW guide

## Choosing a method
| Situation | Method |
|---|---|
| Continuous flow, many items competing, cost of delay differs a lot | WSJF |
| Fixed date or fixed budget, scope must be cut to fit | MoSCoW |
| Both (release train with a hard date) | MoSCoW first to find the Musts, then WSJF to order inside each bucket |

## WSJF (Weighted Shortest Job First)
Score each component **relative to the other items**, on the modified Fibonacci scale 1, 2, 3, 5, 8, 13, 20. Give the smallest item in each column a 1 and score the rest against it, one column at a time.

| Component | Question to ask |
|---|---|
| User/business value | How much do users or the business gain? Is revenue, cost or a key metric affected? |
| Time criticality | Does value decay with delay? Is there a fixed date, a regulatory deadline or a competitor? |
| Risk reduction / opportunity enablement | Does it retire a risk, unblock other work or open a new capability? |
| Job size | Relative effort. Use the estimate from ey-estimation if there is one. |

`Cost of delay = value + time criticality + risk reduction`
`WSJF = cost of delay / job size`

Rules:
- Score column by column, not row by row; it stops one favourite item inflating every column.
- Show the arithmetic in the table.
- Mark inferred scores with `*` and list them under *Assumptions*.
- A high-WSJF item that depends on a low-WSJF item pulls that dependency up. Say so in the rationale.

## MoSCoW
| Bucket | Meaning | Test |
|---|---|---|
| Must | Without it the release fails its goal, is illegal or unsafe | "Would we cancel the release without it?" If no, it is not a Must. |
| Should | Important and painful to leave out, but a workaround exists | |
| Could | Nice to have; first to drop when time runs short | |
| Won't (this time) | Agreed out of scope for this release; recorded so it isn't lost | |

- Keep Musts at or under about 60% of available capacity, so Shoulds and Coulds absorb estimation error.
- Every Must needs a reason tied to the goal, a deadline or a rule.

## Output template
```markdown
# Backlog priority: <product or release> (<yyyy-mm-dd>)
Method: WSJF | MoSCoW | MoSCoW + WSJF
Drivers: <deadlines, OKRs, regulatory dates and their sources>

## Ordered backlog
| Rank | ID | Title | Value | Time crit. | Risk red. | Size | WSJF | MoSCoW | Rationale | Depends on |
|---|---|---|---|---|---|---|---|---|---|---|

## Splits
| Parent | New slices | Pattern used |
|---|---|---|

## Dependency moves
- <ID> moved below <ID> because ...

## Assumptions
- <score or driver inferred, and why>

## Open decisions for the product owner
- <tie or conflict, with the options>
```
