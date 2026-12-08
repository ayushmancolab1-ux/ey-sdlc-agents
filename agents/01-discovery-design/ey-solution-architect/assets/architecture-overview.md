# Architecture overview: <Feature or system name>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Status | draft / at Gate 2 / approved |
| Stories | <links to docs/sdlc/requirements/<feature-slug>.md> |
| Profile stack | <languages, frameworks, datastores, platform> |
| ADRs | <ADR-NNNN list> |

## 1. Summary
<3–5 sentences: what is being built, the recommended approach, and the main trade-off accepted.>

## 2. Drivers
### Scope
- <capability, from stories>

### Quality attributes (ranked)
| Rank | Attribute | Requirement (NFR ID) | Why it ranks here |
|---|---|---|---|
| 1 | <Availability> | <NFR-03: 99.9% monthly> | <business impact> |

### Constraints
- <platform, budget, team skills, regulation, deadline>

## 3. Current state
<Only what this decision needs. "Greenfield" if new. Optional diagram.>

## 4. Options considered
| Option | Summary | Meets top attributes? | Cost and complexity | Key risk |
|---|---|---|---|---|
| A | <summary> | <yes / partly / no, with note> | <low / medium / high> | <risk> |
| B | <summary> | | | |

**Recommendation:** Option <A>, because <reason>. Trade-off accepted: <trade-off>.

## 5. System context (C4 Level 1)
```mermaid
flowchart LR
  user(["<Actor><br/>[Person]"])
  sys["<System><br/>[Software system]<br/><responsibility>"]
  ext["<External system><br/>[External system]"]
  user -- "<intent> [<protocol>]" --> sys
  sys -- "<intent> [<protocol>]" --> ext
```

## 6. Containers (C4 Level 2)
```mermaid
flowchart LR
  subgraph sys["<System> [Software system]"]
    app["<Container><br/>[Container: <technology>]<br/><responsibility>"]
    db[("<Store><br/>[Container: <technology>]")]
  end
  app -- "<intent> [<protocol>]" --> db
```

| Container | Technology | Responsibility | Owner |
|---|---|---|---|
| <name> | <tech> | <responsibility> | <team> |

## 7. Integrations
| From → To | Pattern | Sync/async | Guarantee | Failure handling | Contract |
|---|---|---|---|---|---|
| <Order API → Payment Provider> | <REST> | sync | at-most-once + idempotency key | timeout 3 s, 2 retries, circuit breaker | <provider OpenAPI v2> |

## 8. NFR to design mapping
| NFR | Target | Design tactic | Verified by | Status |
|---|---|---|---|---|
| NFR-01 | p95 < 500 ms | <read-through cache on catalogue> | <load test in QA> | addressed / unresolved |

## 9. Security architecture
- Identity and access: <authn, authz model>
- Data protection: <classification, encryption at rest and in transit, residency>
- Secrets: <secrets manager / Named Credentials>
- Audit and logging: <what is logged, what is never logged>

## 10. Decisions
| ADR | Title | Status |
|---|---|---|
| ADR-NNNN | <title> | proposed |

## 11. Risks
| ID | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| R-1 | <risk> | Medium | High | <mitigation> | <role> |

## 12. Open questions for technical design
- <question>
