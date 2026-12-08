# Technical design checklist

Run this before posting the Gate 2 pack. Mark each item ✓, ✗ (with the fix or open question) or n/a (with the reason). The approver will read the ✗ and n/a lines first.

## 1. Traceability
- [ ] Every story in scope maps to at least one component, and every component maps to a story or an enabling need.
- [ ] Every acceptance scenario has a place in the test strategy outline.
- [ ] Every NFR that applies has a concrete mechanism here (or in the architecture) and a way to verify it.

## 2. Consistency with architecture
- [ ] Containers, names and technologies match the architecture overview.
- [ ] Nothing contradicts an accepted ADR. Conflicts are listed in section 11 with a recommended superseding ADR.
- [ ] New libraries or frameworks are named, justified and within the profile stack (or flagged for an ADR).

## 3. Components
- [ ] Each component has one responsibility and sits in the layer the codebase already uses (for example, controller → service → repository; LWC → Apex controller → service → selector).
- [ ] No business logic in controllers, triggers or UI components.
- [ ] Shared code is reused, not duplicated; new shared code has an owner.
- [ ] Transaction boundaries are stated (what commits together).

## 4. Data model
- [ ] Every entity has a primary key, and every relationship has a cardinality.
- [ ] Types, nullability, defaults, uniqueness and check constraints are stated.
- [ ] Money uses a decimal type with currency; time uses a time-zone-aware type, stored in UTC.
- [ ] Indexes support the main queries (filter and sort columns), and no obviously unbounded query remains.
- [ ] Migrations are backward compatible for a rolling deploy (expand → migrate → contract), or the downtime is called out.
- [ ] Backfill size, duration and rollback are described for large tables.
- [ ] Personal and confidential fields are classified; retention and deletion are described.
- [ ] Salesforce: object and field API names, field-level security, sharing model, record types, and large-data-volume considerations (selective queries, skinny tables).

## 5. API contract
- [ ] OpenAPI 3.1 file present, parses, and every operation has an `operationId`, summary, tags and security.
- [ ] Every error response uses the standard `Problem` schema with a stable `code`.
- [ ] Status codes are correct: 201 + `Location` on create, 204 on empty success, 400 validation, 401/403 auth, 404 not found, 409 conflict, 422 business rule.
- [ ] Collections are paginated with a maximum page size.
- [ ] POST commands that may be retried accept an `Idempotency-Key`.
- [ ] Request schemas set `additionalProperties: false` and size limits on strings and arrays.
- [ ] Breaking changes to an existing contract are listed with a versioning and deprecation plan.

## 6. Flows and error handling
- [ ] A sequence diagram exists for each story's main flow and its most important failure.
- [ ] Every outbound call has a timeout; retries are limited, use backoff and only target transient errors.
- [ ] Partial failure is handled (what if step 2 of 3 fails?): compensation, outbox or a clear manual procedure.
- [ ] Concurrency is addressed: optimistic locking, unique constraints or idempotency for double submits.
- [ ] User-facing messages are defined and never expose internals.

## 7. Security
- [ ] Authentication method stated; authorisation is checked per operation and per record where data is owned.
- [ ] Input is validated at the boundary; queries are parameterised; output is encoded for its context.
- [ ] Secrets come from a secrets manager or platform credential store, never from code or committed config.
- [ ] Sensitive data is masked in logs and errors; nothing sensitive goes into URLs.
- [ ] Salesforce: `with sharing` by default, CRUD/FLS enforced (`WITH USER_MODE` or `Security.stripInaccessible`), bind variables in dynamic SOQL.
- [ ] Threats worth a mention are listed (for example, IDOR on `/{id}`, replay on webhooks, mass assignment).

## 8. Operability
- [ ] Configuration keys and feature flags are listed with defaults.
- [ ] Logs carry a correlation ID; key business events and failures are logged at the right level.
- [ ] Metrics and alerts exist for the new behaviour.
- [ ] The rollout plan (flag, canary, data migration order) and rollback are described.

## 9. Testability
- [ ] Each layer can be tested in isolation (dependencies injectable, clock and IDs controllable).
- [ ] Test data needs are known, with no production data.
- [ ] Contract tests are planned for each API consumed or provided.
- [ ] Apex: bulk tests with 200 records are planned for triggers and batch logic.

## 10. Completeness
- [ ] Open questions have owners; none hides a business rule that the design assumes.
- [ ] Diagrams render and match the text.
