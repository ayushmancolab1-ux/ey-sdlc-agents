# Gate checklists

Use these to build each gate pack. Mark every item **met**, **not met** or **n/a** with a short note and a link to the evidence. Entry criteria decide whether the gate can be held at all; exit criteria are what the approver signs off. If an entry criterion is not met, say so and recommend returning to the phase instead of holding the gate.

Project rules in `.ey-agents/standards/` can add items. They never remove one silently; if a project drops an item, note it as n/a with the reason.

## Gate 1, Story

**Purpose:** the team agrees *what* to build and how it will be accepted.

### Entry criteria
- [ ] A requirements file exists at `docs/sdlc/requirements/<feature-slug>.md`.
- [ ] The clarifying-question round happened and the answers are recorded (or the questions are listed as open).
- [ ] The source inputs (brief, BRD, notes) are referenced.

### Exit criteria
- [ ] Every story has an ID, a "As a … I want … so that …" statement and a priority.
- [ ] Every story passes the INVEST self-check, or the failing letter is explained.
- [ ] Every story has Gherkin scenarios for the happy path, at least one edge case and at least one negative case.
- [ ] The NFR table covers performance, security, availability, accessibility and compliance, each with a measurable target or "n/a + reason".
- [ ] Assumptions and open questions are listed, and each open question has an owner.
- [ ] No business rule is invented: every rule traces to an input or is listed as an assumption.
- [ ] Scope is explicit, including what is out of scope.

### Typical reasons to request changes
Vague acceptance criteria ("should be fast"), stories too large to finish in a sprint, missing negative paths, NFRs without numbers.

## Gate 2, Design

**Purpose:** the team agrees *how* to build it, and the design satisfies the approved stories and NFRs.

### Entry criteria
- [ ] Gate 1 is approved (or disabled, and the log says so).
- [ ] `docs/sdlc/architecture/overview.md` exists, with any new ADRs under `docs/sdlc/architecture/adr/`.
- [ ] `docs/sdlc/design/<feature-slug>.md` exists, plus `<feature-slug>.openapi.yaml` if the feature exposes or changes an API.

### Exit criteria
- [ ] Each significant decision has an ADR in MADR format, with options considered and consequences.
- [ ] C4 context (L1) and container (L2) diagrams render and match the text.
- [ ] Every NFR from Gate 1 maps to a design tactic, or is flagged as unresolved.
- [ ] Technology choices match the profile stack, or an ADR justifies the deviation.
- [ ] The data model has an ER diagram and migration notes (backward compatible, or the break is called out).
- [ ] API contracts use the standard error schema, version and auth scheme; breaking changes are flagged.
- [ ] Security controls (authn, authz, input validation, secrets handling, logging of sensitive data) are described.
- [ ] Every story maps to at least one component, and the test strategy outline covers each story.
- [ ] Risks have an owner and a mitigation. The design doesn't contradict an accepted ADR.

### Typical reasons to request changes
An NFR with no tactic, a breaking API change without a version plan, a new technology with no ADR, missing failure handling for an integration.

## Gate 3, Code

**Purpose:** the build is correct, tested and meets the standards.

### Entry criteria
- [ ] Gate 2 is approved (or disabled, and the log says so).
- [ ] The code is on a branch or PR, and it builds.
- [ ] A review report exists under `docs/sdlc/reviews/`.
- [ ] A test-run report exists under `docs/sdlc/test-runs/`.

### Exit criteria
- [ ] The review verdict is **Approve** or **Approve with comments**, with no open Blocker findings.
- [ ] Every open Major finding has an agreed follow-up (ticket or owner).
- [ ] All automated tests pass; any skipped or quarantined test is listed with a reason.
- [ ] Coverage meets `testing.coverage_threshold` (default 80%) for new and changed code, or the gap is accepted explicitly.
- [ ] Every acceptance criterion maps to at least one test (traceability matrix if available).
- [ ] No secrets in the diff; scanner results are attached if the toolkits are installed.
- [ ] The code follows the loaded standards packs; violations are fixed or waived with a reason.
- [ ] The implementation matches the design, or deviations are recorded in the decisions log.

### Typical reasons to request changes
A Blocker still open, tests edited to make them pass, new logic without tests, coverage drop on changed files.

## Gate 4, Release

**Purpose:** the release is safe to deploy and can be rolled back.

### Entry criteria
- [ ] Gate 3 is approved (or disabled, and the log says so).
- [ ] A security report exists under `docs/sdlc/security/`.
- [ ] A readiness report exists at `docs/sdlc/releases/<version>.md`.
- [ ] Salesforce only: a check-only validation deploy has passed against a sandbox or scratch org, with a runbook.

### Exit criteria
- [ ] The readiness verdict is **Go**, or **Go with conditions** and each condition has an owner.
- [ ] No open Critical or High security findings, or each one has a documented risk acceptance.
- [ ] Release notes list features, fixes and breaking changes, with story IDs.
- [ ] The deployment checklist covers config, secrets in the target environment, migrations and feature flags.
- [ ] The rollback plan is specific (steps, data handling, decision owner, time limit) and was tested where practical.
- [ ] Database migrations are reversible or have a forward-fix plan.
- [ ] Monitoring and alerting for the new behaviour are in place, and the on-call team knows about the release.
- [ ] Stakeholder sign-offs required by the project (for example, business owner, change advisory) are recorded.

### Typical reasons to request changes
No rollback plan, a High security finding without acceptance, an irreversible migration, the validation deploy never run.
