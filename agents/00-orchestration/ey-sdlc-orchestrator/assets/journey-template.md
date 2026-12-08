# Delivery journey: <Feature name>

| Field | Value |
|---|---|
| Feature | <feature name> (`<feature-slug>`) |
| Goal | <one line: the outcome this feature delivers> |
| Story / epic IDs | <e.g. PAY-101, or STORY-001…> |
| Started | YYYY-MM-DD |
| **Current phase** | **1. Discovery** |
| Profile | `.ey-agents/profile.yaml` (or "none, stack inferred: …") |
| Gates enabled | story, design, code, release |
| Approvers | <from `gates.approvers`, or "not set"> |

## Gates

Status values: `pending`, `approved`, `changes requested`, `disabled`.

| Gate | Status | Approver | Timestamp (ISO 8601) | Artefacts |
|---|---|---|---|---|
| Gate 1, Story | pending | | | `docs/sdlc/requirements/<feature-slug>.md` |
| Gate 2, Design | pending | | | `docs/sdlc/architecture/overview.md`, `docs/sdlc/design/<feature-slug>.md` |
| Gate 3, Code | pending | | | `docs/sdlc/reviews/<date>-<branch>.md`, `docs/sdlc/test-runs/<date>.md` |
| Gate 4, Release | pending | | | `docs/sdlc/security/<date>-security-report.md`, `docs/sdlc/releases/<version>.md` |

## Phase log

Newest entry last. Never edit an old entry; add one that supersedes it.

| Date | Phase | Skill | Artefacts | Outcome |
|---|---|---|---|---|
| YYYY-MM-DD | 1. Discovery | ey-requirements-analyst | `docs/sdlc/requirements/<feature-slug>.md` | 6 stories drafted, 3 open questions |
| YYYY-MM-DD | 2. Design and Architecture | ey-solution-architect | — | Gate 2, Design: disabled in profile; continued without approval |

## Decisions log

Record each gate decision verbatim, plus any decision that changes scope, design or plan.

| Timestamp (ISO 8601) | Gate / topic | Decision (verbatim) | By | Follow-up |
|---|---|---|---|---|
| YYYY-MM-DDThh:mm:ssZ | Gate 1, Story | "request changes: split STORY-003, add a negative case for expired cards" | <name or role> | Back to 1. Discovery |
| YYYY-MM-DDThh:mm:ssZ | Gate 1, Story | "approve" | <name or role> | Start 2. Design and Architecture |

## Open risks

| Risk | Impact | Owner | Mitigation | Status |
|---|---|---|---|---|
| <risk> | High / Medium / Low | <owner> | <mitigation> | open |

## Release record

| Version | Deployed on | Deployed by | Outcome |
|---|---|---|---|
| <version> | YYYY-MM-DD | <name or role, reported by the user> | <success / rolled back / partial> |
