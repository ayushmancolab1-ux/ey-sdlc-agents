# Technical design: <Feature name>

| Field | Value |
|---|---|
| Feature slug | `<feature-slug>` |
| Date | YYYY-MM-DD |
| Status | draft / at Gate 2 / approved |
| Stories | <STORY-001, STORY-002 (link to docs/sdlc/requirements/<feature-slug>.md)> |
| Architecture | <link to docs/sdlc/architecture/overview.md> |
| Constraining ADRs | <ADR-NNNN, …> |
| API contract | `<feature-slug>.openapi.yaml` (or "no API surface") |

## 1. Scope
<What this design covers, and what it leaves out.>

## 2. Component breakdown
| Component | Container | Type | Responsibility | New / changed | Stories |
|---|---|---|---|---|---|
| `OrderController` | Order API | REST controller | Validates requests, maps errors | new | STORY-001 |
| `OrderService` | Order API | Service | Applies credit-limit rule, persists order | changed | STORY-001, STORY-002 |

```mermaid
flowchart LR
  ctrl["OrderController<br/>[Component]"] --> svc["OrderService<br/>[Component]"]
  svc --> repo["OrderRepository<br/>[Component]"]
  svc --> credit["CreditLimitClient<br/>[Component]"]
```

## 3. Data model
```mermaid
erDiagram
  CUSTOMER ||--o{ ORDER : places
  ORDER ||--|{ ORDER_LINE : contains
  CUSTOMER {
    uuid id PK
    string name
    decimal credit_limit "not null, default 0"
  }
  ORDER {
    uuid id PK
    uuid customer_id FK
    string status "PENDING, PAID, CANCELLED"
    decimal total "not null"
    timestamptz created_at "not null"
  }
  ORDER_LINE {
    uuid id PK
    uuid order_id FK
    string sku
    int quantity "> 0"
  }
```

### Migration notes
| Change | Type | Backward compatible? | Steps | Rollback |
|---|---|---|---|---|
| Add `customer.credit_limit` | add column | yes (nullable or defaulted) | expand: add column with default → deploy code → backfill | drop column after code rollback |
| Index `order(customer_id, created_at)` | add index | yes | create concurrently / online | drop index |

## 4. API contract
- Spec: `<feature-slug>.openapi.yaml` (OpenAPI 3.1).
| Method | Path | Purpose | Auth / scope | Idempotent | Stories |
|---|---|---|---|---|---|
| POST | `/v1/orders` | Create an order | `orders:write` | with `Idempotency-Key` header | STORY-001 |
| GET | `/v1/orders/{orderId}` | Get an order | `orders:read` | yes | STORY-002 |

**Breaking changes:** <none, or the list with the versioning plan>

## 5. Sequence diagrams
### Main flow: <name>
```mermaid
sequenceDiagram
  actor C as Customer
  participant W as Web App
  participant A as Order API
  participant D as Order DB
  C->>W: Place order
  W->>A: POST /v1/orders (Idempotency-Key)
  A->>D: Check credit limit and insert order
  D-->>A: Order created
  A-->>W: 201 Created + Location
  W-->>C: Confirmation
```

### Failure flow: <name>
```mermaid
sequenceDiagram
  participant W as Web App
  participant A as Order API
  W->>A: POST /v1/orders
  A-->>W: 422 CREDIT_LIMIT_EXCEEDED (problem+json)
  W-->>W: Show "Order exceeds your credit limit"
```

## 6. Error handling
| Error code | HTTP | When | User sees | Retry? |
|---|---|---|---|---|
| `VALIDATION_FAILED` | 400 | Request fails schema or field rules | Field-level messages | no |
| `CREDIT_LIMIT_EXCEEDED` | 422 | Order total above available credit | "Order exceeds your credit limit" | no |
| `DEPENDENCY_TIMEOUT` | 503 | Downstream call times out | "Please try again" | yes, with backoff |

| Dependency | Timeout | Retries | Circuit breaker | Fallback |
|---|---|---|---|---|
| <Credit service> | 2 s | 2, exponential with jitter | open after 50% failures in 30 s | reject with 503 |

## 7. Security controls
- **Authentication:** <OAuth 2.0 bearer / session / Salesforce user context>
- **Authorisation:** <per operation: role, scope or permission set; record-level rules>
- **Input validation:** <schema validation at the boundary; size limits; allow-lists>
- **Sensitive data:** <fields classified as personal or confidential; masking in logs; encryption>
- **Salesforce (if relevant):** `with sharing`, `WITH USER_MODE` or `Security.stripInaccessible`, bind variables in SOQL.
- **Audit:** <events written to the audit log>

## 8. Configuration and feature flags
| Key | Default | Where set | Notes |
|---|---|---|---|
| `orders.credit-check.enabled` | false | environment config | flag for staged rollout |

## 9. Observability
- Logs: <key events, with correlation ID; never log card numbers or tokens>
- Metrics: <counters and latency histograms>
- Alerts: <condition → who is paged>

## 10. Test strategy outline
| Story / scenario | Unit | Integration | Contract | E2E | Notes |
|---|---|---|---|---|---|
| STORY-001 happy path | ✓ | ✓ | ✓ | ✓ | |
| STORY-001 credit exceeded | ✓ | ✓ | | | |

- Test data: <fixtures and builders needed>
- NFR checks: <load test target, accessibility scan, security tests>

## 11. ADR consistency and conflicts
| ADR | Consistent? | Note |
|---|---|---|
| ADR-NNNN | yes / conflict | <if conflict: what and the recommended superseding ADR> |

## 12. Open questions
| ID | Question | Blocks | Owner |
|---|---|---|---|
| Q-1 | <question> | <component or story> | <role> |
