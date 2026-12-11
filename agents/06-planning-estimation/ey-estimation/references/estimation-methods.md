> **REPLACE WITH EY OFFICIAL**: industry-default content until EY's official estimation guidance is supplied.

# Estimation methods

## Story points (Fibonacci)
Scale: 1, 2, 3, 5, 8, 13, 20, 40, 100. Points measure **relative size** (effort, complexity and uncertainty together), not hours.

| Points | Typical meaning (calibrate with the team's own references) |
|---|---|
| 1 | Trivial, well understood, one place to change |
| 2-3 | Small, known pattern, a few files and tests |
| 5 | Moderate; some unknowns or an integration point |
| 8 | Large; several components or notable unknowns. Consider a split |
| 13 | Too large for most teams' sprints. Split before committing |
| 20+ | Epic-sized. Split or use t-shirt sizes instead |

## T-shirt sizes
For epics and roadmap items where points would be false precision.

| Size | Rough relation to points (calibrate per team) |
|---|---|
| XS | up to 3 |
| S | 3-8 |
| M | 8-20 |
| L | 20-40 |
| XL | 40+; split before planning |

## Three-point (PERT) ranges
For date or budget forecasts. For each item give optimistic (O), most likely (M) and pessimistic (P) in the same unit (points or person-days).

- Expected value: `E = (O + 4M + P) / 6`
- Standard deviation: `SD = (P - O) / 6`
- For a set of independent items: `E_total = sum(E)`, `SD_total = sqrt(sum(SD^2))`
- Approximate ranges: 68% ≈ `E_total ± SD_total`, 85% ≈ `E_total + 1.04 × SD_total` as the upper bound, 95% ≈ `E_total ± 2 × SD_total`.

The pessimistic value should cover realistic bad cases (integration surprises, rework after review), not disasters; disasters belong in the RAID log.

## Confidence levels
| Level | Meaning |
|---|---|
| High | Similar work done before; acceptance criteria clear; no external dependency |
| Medium | Some new territory or an external dependency with a known contact |
| Low | Major unknowns, unclear criteria or new technology. Propose a spike or a split |

## Reference-class estimation
1. Pick two or three finished items the team agrees on as anchors (for example, one 2, one 5, one 8).
2. For each new item ask: smaller than, about the same as, or bigger than each anchor?
3. Use actual outcomes of similar past items, where known, to adjust: if similar work overran by 40% before, say so and widen the range.

## Estimation checklist
- [ ] Every item has a size or range, a confidence level and at least one stated assumption.
- [ ] Test effort, code review, documentation and deployment steps were included.
- [ ] Items above the split threshold are flagged with a split suggestion.
- [ ] Low-confidence items have a spike with a time box and a question.
- [ ] Similar items have consistent sizes, or the difference is explained.
- [ ] Totals were compared with known velocity or past actuals, and gaps are flagged.
- [ ] No points were converted into hours per person.
- [ ] Contingency, if any, is a separate named line.
