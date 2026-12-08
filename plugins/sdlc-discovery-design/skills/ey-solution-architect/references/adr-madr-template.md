# ADR template (MADR)

Architecture decision records follow MADR (Markdown Any Decision Records, see adr.github.io/madr). One decision per file, saved as `docs/sdlc/architecture/adr/NNNN-<kebab-case-title>.md`, numbered after the highest existing ADR.

## When to write one
Write an ADR when a decision is **costly to reverse**, **affects several components or teams**, **deviates from the profile stack** or **trades off one quality attribute against another**. Don't write one for choices the profile or standards already settle (for example, "use JUnit 5" in a Java project).

## Status lifecycle
`proposed` → `accepted` (at Gate 2, Design) → optionally `deprecated` or `superseded by NNNN`. Also `rejected` when the gate turns it down. Never edit the decision of an accepted ADR; write a new one that supersedes it.

## Template
Copy everything below the line.

---

```markdown
# NNNN. <Short title as a decision, e.g. "Use an outbox table to publish order events">

- Status: proposed
- Date: YYYY-MM-DD
- Deciders: <roles, e.g. solution architect, tech lead>
- Consulted: <roles>
- Related: <stories, NFR IDs, other ADRs>

## Context and problem statement
<2–5 sentences. What forces are at play? What question does this ADR answer? Phrase the question explicitly,
e.g. "How do we publish order events reliably without distributed transactions?">

## Decision drivers
- <quality attribute or constraint, e.g. NFR-03 no lost events>
- <e.g. team already runs PostgreSQL; no new infrastructure this quarter>

## Considered options
1. <Option A>
2. <Option B>
3. <Option C, if genuinely considered>

## Decision outcome
Chosen option: "<Option A>", because <the drivers it satisfies best and the trade-off accepted>.

### Consequences
- Good: <benefit>
- Bad: <cost or risk accepted>
- Neutral: <side effect worth knowing>

### Confirmation
<How we will know the decision is implemented and working: a review check, a fitness test, a metric, an alert.>

## Pros and cons of the options

### <Option A>
- Good, because <argument>
- Bad, because <argument>

### <Option B>
- Good, because <argument>
- Bad, because <argument>

## More information
<Links to spikes, benchmarks, the C4 diagram section, follow-up ADRs. Relative links only.>
```

---

## Worked example (abbreviated)

```markdown
# 0004. Use an outbox table to publish order events

- Status: proposed
- Date: 2026-03-02
- Deciders: solution architect, payments tech lead
- Related: STORY-012, NFR-03, ADR-0002

## Context and problem statement
The order service must publish an OrderPaid event whenever an order is paid. Writing to the database and the
broker in one step can lose or duplicate events if either fails. How do we publish reliably?

## Decision drivers
- NFR-03: no lost events; duplicates are acceptable if consumers are idempotent
- No distributed transactions (the broker doesn't support XA)

## Considered options
1. Transactional outbox with a relay
2. Publish after commit, with retries

## Decision outcome
Chosen option: "Transactional outbox", because it guarantees at-least-once delivery using the existing
PostgreSQL database. We accept a short publish delay (under 2 s) and the need for idempotent consumers.

### Consequences
- Good: no lost events if the broker is down; the event is committed with the order.
- Bad: one more component (the relay) to run and monitor.

### Confirmation
An integration test kills the broker mid-transaction and asserts the event is published after recovery.
```

## Writing tips
- Title in the imperative, stating the decision, not the topic ("Use X for Y", not "Messaging").
- Keep each option's description short and fair. If an option was never realistic, leave it out.
- Tie drivers to NFR and story IDs so the gate approver can trace them.
- Record the trade-off you accepted in plain words. That is the part future readers need most.
