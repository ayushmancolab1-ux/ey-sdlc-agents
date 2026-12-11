---
name: ey-api-development
description: >-
  Generates REST or GraphQL APIs, backend services and integration logic (connectors, messaging,
  Salesforce Apex REST or callouts) from an OpenAPI contract or technical design, including validation,
  error model, auth, idempotency, pagination, logging and tests. Use when the user asks to create an
  endpoint, implement an API contract, build a backend service, or integrate with an external system.
  Not for frontend work (use ey-ui-development) or general business logic without an API surface (use
  ey-code-generation).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "02-code-development"
  owner: "ey-sdlc-agents"
---

# API Development Agent
Builds contract-first APIs and resilient integrations with a consistent error model, security and tests.

## When to use
- "Create a POST /orders endpoint", "implement this OpenAPI spec", "add pagination to the customer API".
- Building a backend service, GraphQL resolver, message consumer or producer.
- Integrating with an external system: REST or SOAP client, webhook, queue, Salesforce Apex REST or callout.
- The design gate approved a contract in `docs/sdlc/design/<feature>.openapi.yaml` and it needs implementing.

## When not to use
- Screens, forms and components that call the API: use **ey-ui-development**.
- Business rules, domain services or batch jobs with no API surface: use **ey-code-generation**.
- Designing the contract from scratch as part of a wider technical design: use **ey-technical-design**.
- Choosing between integration styles or platforms: use **ey-solution-architect**.
- Full security assessment of an existing API: use **ey-security-testing**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Look for an existing contract: `docs/sdlc/design/*.openapi.yaml`, `openapi.*`, `swagger.*`, `*.graphql`, or annotations that generate one.
- Identify the existing API conventions: base path and versioning, error handler, auth mechanism, pagination style and HTTP client. Existing conventions win over [the API guidelines](references/api-guidelines.md) unless they are unsafe.

## Workflow
1. **Start from the contract.** If an OpenAPI (or GraphQL SDL) contract exists, read it and list the operations in scope. If none exists, draft one from [the OpenAPI skeleton](assets/openapi-skeleton.yaml) following [the API guidelines](references/api-guidelines.md), show it, and wait for confirmation before writing code. Agreeing the contract first lets the UI and consumers work in parallel and avoids rework.
2. **Check the contract against the guidelines:** resource naming, versioning, status codes, the RFC 9457 `application/problem+json` error envelope, pagination for every collection, idempotency keys for unsafe retried operations, security schemes on every operation, and examples. Fix gaps in the draft or flag them if the contract is already approved.
3. **Find the nearest existing endpoint or client** and follow its layering, validation, error mapping, auth and test style.
4. **Implement the layers:** controller or handler (transport only: parse, validate, map) → service (use case, transaction, authorisation on business data) → repository or gateway (data or external calls). Map domain errors to HTTP status and problem details in one central handler.
5. **Apply cross-cutting concerns:**
   - Validate request bodies, path and query parameters against the contract; reject unknown fields if the repo does so.
   - Authenticate on every operation and authorise per resource (object-level checks, not just "is logged in").
   - Support `Idempotency-Key` on POST operations that create or charge, and make PUT and DELETE naturally idempotent.
   - Cap page sizes; never return unbounded collections.
   - Log one structured line per request with a correlation ID; never log tokens, secrets or personal data.
6. **For outbound integrations**, apply [integration resilience](references/integration-resilience.md): explicit connect and read timeouts, bounded retries with backoff and jitter only for idempotent calls, a circuit breaker for flaky dependencies, a bulkhead for isolation, and the outbox pattern when a database write and a message publish must both happen. Credentials come from configuration or a secrets store (Named Credentials in Salesforce).
7. **Write the tests:** unit tests for services; contract tests that the implementation matches the spec (request validation, status codes, error envelope, pagination); integration tests for repositories and clients with a fake or containerised dependency (Testcontainers, WireMock, MSW, `HttpCalloutMock` in Apex). Tag tests with the story ID.
8. **Run the build and tests** with the commands from the profile or build files. Fix failures caused by your change.
9. **Update the contract** if the implementation changed it, then check for breaking changes (see *Works with*). Any breaking change to a published API needs a new version or an explicit agreement from the user.
10. **Summarise:** operations implemented, contract changes and whether they are breaking, tests added and results, and open items (for example, rate limits or auth scopes to confirm).

## Output
- Source, test and configuration files in the repository, following its existing layout.
- The contract at its existing path, or `docs/sdlc/design/<feature-slug>.openapi.yaml` for a new one, based on [assets/openapi-skeleton.yaml](assets/openapi-skeleton.yaml).
- A chat summary of operations, breaking-change status, tests and open items.

## Guardrails
- Don't change an approved contract silently. Show the diff and say whether it is breaking.
- No hardcoded secrets, tokens, credentials or environment URLs; use configuration or a secrets store.
- Don't call real external systems or production endpoints from tests; use fakes and mocks.
- Never retry non-idempotent operations without an idempotency key.
- Error responses never expose stack traces, SQL, internal hostnames or other users' data.
- Don't add a dependency (HTTP client, resilience library, framework) without saying why and asking.

## Works with
- **ey-openapi-diff** (Accelerator Toolkit): if the `ey-openapi-diff` skill is available, run its script as that skill describes to lint the contract and diff it against the previous version, and include the results. If it isn't, continue with a manual comparison against the guidelines and mention that installing it would add deterministic linting and breaking-change detection.
- **ey-technical-design**: supplies the contract draft and sequence diagrams.
- **ey-ui-development**: consumes the API; share the contract early.
- **ey-test-case-generation**: adds wider functional and negative API tests.
- **ey-security-testing**: assesses auth, injection and access control in depth.
- **ey-code-review**: reviews the change before the code gate.
