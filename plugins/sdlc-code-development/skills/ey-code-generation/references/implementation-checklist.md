# Implementation checklist

Run through this before you summarise the change. Every "no" is either fixed or listed as a deviation or follow-up in the change summary.

## Scope
- [ ] Every acceptance criterion in scope maps to code and at least one test.
- [ ] Nothing outside the story was changed, except what the change needs to compile or run (callers, wiring, fixtures).
- [ ] Deviations from the technical design are listed with the reason.

## Fit with the codebase
- [ ] New files sit where similar files already live, with matching names and suffixes.
- [ ] The nearest existing example's patterns were followed (DI style, error types, logging, test style).
- [ ] Existing helpers, base classes and utilities were reused instead of duplicated.
- [ ] Layering holds: no business rules in entry points, no I/O in domain code, dependencies point inward.

## Correctness
- [ ] Null, empty, zero, negative, maximum and boundary inputs are handled or rejected.
- [ ] Money uses a decimal type; time uses UTC and the injected clock.
- [ ] Collections and queries are bounded; no N+1 access or query/DML in loops (Apex: bulk-safe for 200 records).
- [ ] Shared mutable state is avoided or synchronised; async work is awaited and cancellable.
- [ ] Transactions wrap exactly one use case; partial failure leaves data consistent.

## Errors and logging
- [ ] Input is validated at the boundary with a specific error.
- [ ] No empty catch blocks; causes are preserved; exceptions are logged once.
- [ ] Resources are always released.
- [ ] Log lines are structured, carry a correlation ID, and contain no secrets or personal data.

## Security
- [ ] No hardcoded secrets, credentials, tokens, environment URLs or record IDs.
- [ ] Queries are parameterised; no string-built SQL, SOQL, shell commands or file paths from user input.
- [ ] Authorisation is checked where the use case needs it (Apex: sharing declared, CRUD/FLS enforced).

## Configuration and dependencies
- [ ] New settings are read from configuration, typed and validated at startup, with documented defaults.
- [ ] No new dependency was added without the user's agreement; any that was is pinned per the repo's convention.

## Tests
- [ ] Happy path, edge and negative tests exist for each criterion, in Arrange-Act-Assert form.
- [ ] Every test asserts behaviour; none passes just because no exception was thrown.
- [ ] Mocks only at boundaries; time and IDs are deterministic.
- [ ] Tests are tagged with the story ID.
- [ ] Existing tests still pass and none were weakened, skipped or deleted.

## Build
- [ ] The build and test commands ran and passed, or the summary says exactly what wasn't run and why.
- [ ] Linters and formatters configured in the repo report no new issues.
