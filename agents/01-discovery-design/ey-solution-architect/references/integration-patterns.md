# Integration patterns

Pick a pattern per interaction, then state its delivery guarantee, its failure handling and who owns the contract. Record significant choices in an ADR.

## 1. Choose the style

| Question | If yes | If no |
|---|---|---|
| Does the caller need the answer to continue (user waiting, validation)? | Synchronous request/response | Asynchronous |
| Must the work survive the target being down for minutes or hours? | Asynchronous (queue or event) | Either |
| Do several consumers care about the same fact? | Publish/subscribe events | Point-to-point |
| Is the volume large and latency tolerant (nightly, millions of rows)? | Batch / bulk transfer or file | Message or API |
| Does the target change state in another system you don't own? | Async with idempotency and reconciliation | — |

## 2. Pattern catalogue

| Pattern | Use for | Watch out for |
|---|---|---|
| **REST request/response** | Queries and commands that need an immediate answer | Timeouts, retries on non-idempotent calls, chatty call chains |
| **GraphQL** | Client-driven reads across several resources (BFF for rich UIs) | Unbounded queries (set depth and cost limits), N+1 resolvers, caching |
| **gRPC** | Low-latency service-to-service calls inside a trust boundary | Browser support, contract versioning, load balancing of long-lived connections |
| **Message queue (point-to-point)** | Work distribution, load levelling, commands to one consumer | Poison messages (use a dead-letter queue), ordering, duplicate delivery |
| **Publish/subscribe events** | Notifying many consumers that something happened | Event schema evolution, consumers relying on ordering, replay |
| **Transactional outbox** | Publishing an event reliably with a database change | A relay to run; at-least-once means consumers must be idempotent |
| **Saga (orchestrated or choreographed)** | Business transactions across services without distributed locks | Compensating actions for every step; visibility of the overall state |
| **API gateway / BFF** | One entry point for clients; auth, rate limits, aggregation | Becoming a monolith of business logic; single point of failure |
| **Anti-corruption layer** | Integrating a legacy or third-party model without leaking it | Mapping drift when the external model changes |
| **Change data capture** | Streaming database changes to other systems without changing the app | Exposes internal schema; needs a contract on top |
| **Batch file / bulk API** | Large periodic transfers | Partial failures, reprocessing, file validation, late files |
| **Webhook (inbound callback)** | A partner notifies you of an event | Signature verification, replay protection, retries from the sender |

## 3. Reliability checklist (every integration)
- **Timeout** set on every outbound call, shorter than the caller's own timeout.
- **Retries** only for transient errors (timeouts, 429, 502, 503, 504), with exponential backoff and jitter, and a maximum number of attempts.
- **Idempotency**: retried commands carry an idempotency key, and the receiver de-duplicates. Message consumers are idempotent.
- **Circuit breaker** or bulkhead for dependencies that can be slow, so one failing system doesn't exhaust threads or connections.
- **Dead-letter queue** with alerting and a documented replay procedure.
- **Ordering**: state whether order matters; if it does, partition by key (for example, order ID).
- **Delivery guarantee** stated explicitly: at-most-once, at-least-once or effectively-once (at-least-once plus idempotency).
- **Reconciliation** for money, stock or anything regulated: a periodic job that compares both sides.
- **Observability**: correlation ID passed across every hop; metrics for latency, error rate and queue depth.

## 4. Security checklist
- Authentication between systems: OAuth 2.0 client credentials, mTLS, or platform identity (managed identity, IAM roles). No shared static passwords.
- Credentials stored in a secrets manager or the platform's credential store (for example, Salesforce Named Credentials), never in code or config files.
- Least-privilege scopes per integration.
- Validate and size-limit every inbound payload; verify webhook signatures.
- Encrypt in transit (TLS 1.2+). Classify the data that crosses the boundary and check residency rules.

## 5. Salesforce-specific notes
| Need | Pattern on Salesforce |
|---|---|
| Call out to an external REST API | Apex callout through a Named Credential; Queueable for async; mind callout limits per transaction |
| External system pushes changes in | Salesforce REST/Composite API, or Platform Events for decoupling |
| Notify external systems of record changes | Change Data Capture or Platform Events, consumed through the Pub/Sub API |
| High-volume data load | Bulk API 2.0, outside business hours, with error file handling |
| Show external data without copying | Salesforce Connect (external objects) |
| Long-running orchestration | Middleware owns the orchestration; Salesforce keeps the user-facing state |

Avoid synchronous callouts from triggers, DML before callouts in the same transaction, and polling loops in Apex.

## 6. Contract ownership
For each integration, record: provider, consumer(s), contract format (OpenAPI, AsyncAPI, JSON Schema, file spec), versioning policy, and the change-notification channel. Breaking changes need a new version and a deprecation window agreed with every consumer.
