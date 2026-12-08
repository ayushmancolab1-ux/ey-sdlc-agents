# Release readiness checklist

Each item has an ID, whether it **blocks** a Go, where to find evidence, and what counts as a Pass. Record every item as Pass, Fail, Waived (named approver + reason from the user) or Unknown (no evidence). Unknown on a blocking item means No-go.

Profile settings override defaults (for example `testing.coverage_threshold`, `gates.enabled`). Drop items that don't apply (no database, not Salesforce) and say so in the report rather than leaving them blank.

## A. Scope and approvals

| ID | Item | Blocks | Evidence | Pass when |
|---|---|---|---|---|
| A1 | Version and git range agreed | Yes | Tags, release branch, user confirmation | Version, `from..to` range and release commit recorded |
| A2 | Story gate approved for every story in scope | Yes | `docs/sdlc/JOURNEY.md` gate table | Approved with approver and timestamp (only for enabled gates) |
| A3 | Design gate approved | Yes | `docs/sdlc/JOURNEY.md`, `docs/sdlc/architecture/` | Approved, or not applicable with a recorded reason |
| A4 | Code gate approved | Yes | `docs/sdlc/JOURNEY.md`, `docs/sdlc/reviews/` | Approved; no open Blocker findings in reviews of the range |
| A5 | Scope matches the plan | No | Story list vs commits (`git log --format='%s' <range>`) | No unplanned features; extras listed and accepted |

## B. Build and tests

| ID | Item | Blocks | Evidence | Pass when |
|---|---|---|---|---|
| B1 | CI green on the release commit | Yes | CI status, `docs/sdlc/test-runs/<date>.md` | Build and all required jobs pass on the exact commit |
| B2 | Unit and integration tests pass | Yes | Latest test run | 0 failures; skipped tests listed with reasons |
| B3 | End-to-end / regression suite passes | Yes | E2E report | Critical journeys pass |
| B4 | Coverage at or above threshold | Yes | Coverage report, `ey-coverage-gap-report` | Overall ≥ threshold (default 80%); diff coverage reported |
| B5 | No known flaky tests hiding failures | No | Flaky-test report | Flaky tests quarantined with tickets |
| B6 | Traceability complete | No | `ey-traceability-matrix` output | Every story in scope has at least one passing test |
| B7 | Performance acceptable | No | `docs/sdlc/performance/`, load test results | No regression beyond agreed budget on key endpoints |
| B8 | UAT / business sign-off | Yes (if required by the project) | UAT record | Signed off by the named business owner |

## C. Security and compliance

| ID | Item | Blocks | Evidence | Pass when |
|---|---|---|---|---|
| C1 | No open Critical or High security findings | Yes | `docs/sdlc/security/` | All closed, or risk-accepted by a named approver |
| C2 | No secrets in code or recent history | Yes | `ey-secrets-scan` results | No true positives open; rotated credentials confirmed |
| C3 | No known exploitable vulnerable dependencies | Yes | `ey-dependency-audit` results | No Critical/High with a fix available left unpatched |
| C4 | SBOM and licences | No | `ey-sbom-generate` output | SBOM produced if the project requires it; no disallowed licences |
| C5 | Data protection changes reviewed | Yes (if personal data touched) | Design/ADR, privacy review | New personal-data flows approved |

## D. Data, configuration and infrastructure

| ID | Item | Blocks | Evidence | Pass when |
|---|---|---|---|---|
| D1 | Database migrations reviewed and tested | Yes | Migration files in range (`db/migration`, `migrations/`, Liquibase changelogs) | Applied cleanly on a production-like copy; duration known |
| D2 | Migrations backward compatible or sequenced | Yes | Migration review | Old app version works with new schema (expand/contract), or downtime agreed |
| D3 | Down-migration or restore path exists | Yes | Rollback plan | Reversible script, or tested backup restore and forward-fix plan |
| D4 | Configuration and secrets set in target | Yes | Config diff, environment checklist | New keys present in target; values managed in the secret store |
| D5 | Feature flags defined | No | Flag config | New features behind flags have a default and owner |
| D6 | Infrastructure changes applied or planned | Yes (if any) | IaC plan output | Plan reviewed; no unexpected destroys |
| D7 | Backward-compatible APIs or consumers notified | Yes (if breaking) | `docs/sdlc/analysis/impact-*.md`, API diff | Consumers notified and ready, or versioned endpoint |

## E. Salesforce (when `stack.platform` includes salesforce)

| ID | Item | Blocks | Evidence | Pass when |
|---|---|---|---|---|
| E1 | Check-only validation succeeded against the target | Yes | `ey-salesforce-deployment` runbook, `ey-sf-deploy-validate` result | Validation succeeded on the release manifest; job ID recorded |
| E2 | Apex tests and coverage | Yes | Validation result | Specified/local tests pass; each class and trigger in the deployment ≥ 75% |
| E3 | Manual pre/post steps documented | Yes | Runbook | Permission set assignments, data loads, settings listed with owners |
| E4 | Destructive changes reviewed | Yes (if any) | `destructiveChanges*.xml` | Every deletion confirmed by a human; dependent metadata removed first |
| E5 | Static scan clean | No | `ey-apex-static-scan` | No High findings open |

## F. Operations and communication

| ID | Item | Blocks | Evidence | Pass when |
|---|---|---|---|---|
| F1 | Deployment checklist written | Yes | Release document | Ordered steps with owners and timing |
| F2 | Rollback plan written and feasible | Yes | Release document | Triggers, owner, steps, data handling, verification |
| F3 | Change ticket / CAB approval | Yes (if the organisation requires it) | Change record ID | Approved for the window |
| F4 | Monitoring and alerts ready | No | Dashboards, alert rules | Key metrics and error-rate alerts exist for changed services |
| F5 | Release notes ready for each audience | No | Release document | User-facing and operations notes written |
| F6 | Support and stakeholders informed | No | Comms plan | Support briefed; downtime notice sent if any |
| F7 | Release window and freeze respected | Yes | Calendar | No conflict with freeze periods or other releases |

## Verdict rules
- **Go:** all applicable blocking items Pass (or are Waived by a named approver).
- **Go with conditions:** all blocking items Pass or Waived; one or more non-blocking items Fail or Unknown, each with an owner and due date.
- **No-go:** any blocking item Fails or is Unknown.

The verdict is a recommendation. The decision is the human's at Gate 4.

## Rollback plan essentials
- **Triggers:** measurable (for example "5xx rate > 2% for 10 minutes", "checkout success < 95%", "critical defect in smoke test").
- **Decision owner** and the maximum time to decide.
- **Per component:** how to restore the previous version (redeploy previous artefact or image tag, toggle flag off, Salesforce: deploy the previous version's metadata from the release tag through the normal validated process).
- **Data:** down-migrations, restore from the pre-deployment backup (with expected data loss window), or forward-fix when data can't be reversed. Say which applies to each migration.
- **Verification:** the smoke tests and metrics that confirm the rollback worked.
- **Communication:** who is told, and how.

## Smoke test essentials
- Health endpoints and version endpoint return the new version.
- One read and one write path per changed feature.
- Login and the top two business journeys.
- Error rate and latency compared with the pre-release baseline for 30 minutes.
