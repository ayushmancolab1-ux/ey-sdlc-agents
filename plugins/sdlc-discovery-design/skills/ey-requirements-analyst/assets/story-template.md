# Requirements: <Feature name>

| Field | Value |
|---|---|
| Feature slug | `<feature-slug>` |
| Version | 0.1 (draft) |
| Date | YYYY-MM-DD |
| Sources | <brief / BRD / meeting notes, with dates> |
| Story ID pattern | `<from integrations.issue_key_pattern, or STORY-NNN>` |
| Gate 1, Story | pending |

## 1. Summary
<2–4 sentences: the business problem, who has it, and the outcome this feature delivers.>

### In scope
- <capability>

### Out of scope
- <explicitly excluded capability, and where it will be handled if known>

## 2. Actors
| Actor | Description | Notes |
|---|---|---|
| <Customer> | <who they are, how they reach the system> | <permissions, channel> |

## 3. Epics
| ID | Epic | Goal | Stories |
|---|---|---|---|
| EPIC-01 | <name> | <business outcome> | STORY-001, STORY-002 |

## 4. Stories

### STORY-001: <short title>
- **Epic:** EPIC-01
- **Story:** As a <role>, I want <capability>, so that <benefit>.
- **Priority:** Must / Should / Could / Won't (this time)
- **Size hint:** S / M / L
- **Dependencies:** <story IDs, systems, data, or "none">
- **Business rules:** <numbered rules, each traced to a source or marked "assumption A-n">

**Acceptance criteria**
```gherkin
Feature: <feature name>

  Background:
    Given <shared precondition>

  Scenario: <happy path>
    Given <context with concrete values>
    When <single action>
    Then <observable outcome>

  Scenario: <edge case>
    Given <boundary context>
    When <action>
    Then <outcome>

  Scenario: <negative case>
    Given <invalid or unauthorised context>
    When <action>
    Then <rejection and the message or code the user sees>
```

**Definition of done**
- [ ] All scenarios pass as automated tests tagged `STORY-001`.
- [ ] Code reviewed; Gate 3 criteria met.
- [ ] NFR targets that apply to this story are verified.
- [ ] User-facing text and errors reviewed; accessibility checks pass.
- [ ] Documentation and release notes updated.

**INVEST:** I ✓ · N ✓ · V ✓ · E ✓ · S ✓ · T ✓ <or the failing letter and why>

<!-- repeat for each story -->

## 5. Non-functional requirements
| ID | Category | Requirement | Target (measurable) | Source | Applies to |
|---|---|---|---|---|---|
| NFR-01 | Performance | <response time for …> | p95 < 500 ms at 50 req/s | <source or assumption A-n> | STORY-001 |
| NFR-02 | Security | <authn, authz, data protection> | <e.g. role-based access; PII encrypted at rest> | | all |
| NFR-03 | Availability | <uptime, recovery> | <e.g. 99.9% monthly; RPO 15 min; RTO 1 h> | | all |
| NFR-04 | Accessibility | <standard> | WCAG 2.2 AA | | UI stories |
| NFR-05 | Compliance | <regulation, retention, audit> | <e.g. audit log kept 7 years> | | |

## 6. Assumptions
| ID | Assumption | Impact if wrong | To confirm with |
|---|---|---|---|
| A-1 | <assumption> | <impact> | <role> |

## 7. Open questions
| ID | Question | Why it matters | Owner | Status |
|---|---|---|---|---|
| Q-1 | <question> | <which story or rule it blocks> | <role> | open |

## 8. Revision history
| Version | Date | Change | By |
|---|---|---|---|
| 0.1 | YYYY-MM-DD | First draft | ey-requirements-analyst |
