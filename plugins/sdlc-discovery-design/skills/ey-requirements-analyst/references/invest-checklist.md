# INVEST self-check

Run this on every story before the Story gate. A story that fails a letter is either split, rewritten or kept with a note saying which letter fails and why. Don't tick a letter you didn't check.

| Letter | Question | Passes when | Common fix |
|---|---|---|---|
| **I**ndependent | Can this story be built, tested and released without waiting for another story in the same sprint? | Dependencies are on finished work or on stable external systems | Merge tightly coupled stories, or reorder so the dependency ships first |
| **N**egotiable | Does it describe the need, leaving room to agree the how? | No UI layout, table names or class names in the story text | Move solution detail to design notes; keep the outcome |
| **V**aluable | Would an actor (user, customer, operator, regulator) notice and care if it shipped alone? | The "so that" names a real benefit | Slice vertically (thin end-to-end), not by layer ("build the database") |
| **E**stimable | Could the team size it today? | No unknowns that could change size by more than 2× | Add a time-boxed spike story, or raise an open question |
| **S**mall | Can it be finished in a few days, well inside a sprint? | Up to about 5 scenarios and one main flow | Split (see patterns below) |
| **T**estable | Could a tester write a pass/fail test from the criteria alone? | Gherkin with concrete values; NFRs measurable | Replace adjectives ("fast", "easy") with numbers and observable outcomes |

## Splitting patterns
Use the first that fits; each produces stories that still deliver value on their own.
1. **Workflow steps:** "submit, approve, notify" becomes three stories, each usable on its own (start with the simplest path end to end).
2. **Business rule variations:** one story per rule ("domestic transfer", "international transfer").
3. **Happy path first, then exceptions:** ship the main flow, then "handle declined card" separately.
4. **Data variations:** one input type first (CSV), more later (Excel, API).
5. **Operations (CRUD):** "create" and "view" before "edit" and "delete" if they are separable.
6. **Roles:** "customer cancels order" and "agent cancels order on behalf of customer".
7. **Performance later:** make it work for a small volume, then a separate story for the volume target, if the NFR allows a phased approach.
8. **Spike:** time-boxed research when the team can't estimate; its output is a decision, not code.

## Red flags
- A story that names a technology ("As a user I want a REST endpoint…"). That is a task, not a story.
- "As a system, I want…". Find the actor who benefits, or treat it as a technical enabler and say so.
- Acceptance criteria that repeat the story text, or that only cover the happy path.
- Criteria with "etc.", "and so on", "as appropriate", "user-friendly", "quickly".
- More than one "and" in the "I want" clause: probably two stories.
- A story that can only be tested after three other stories are done.

## Quick quality questions
- Does every scenario have exactly one `When`?
- Are the error messages or codes the user sees specified for negative cases?
- Are permissions covered (who may and may not do this)?
- Are boundaries covered (zero, maximum, just over the maximum, empty, duplicate)?
- Is anything time-dependent (cut-off times, time zones, expiry) stated with its time zone?
