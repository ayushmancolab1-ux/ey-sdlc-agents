---
name: ey-contract-testing
description: >-
  Adds consumer-driven contract tests between services with Pact (pact-js, pact-jvm, pact-python,
  PactNet), wires provider verification and can-i-deploy checks into CI through a Pact Broker or
  PactFlow, and sets up schema-based contract checks for REST, asynchronous messages and events
  (AsyncAPI, Avro, JSON Schema, schema registries) and GraphQL. Use when the user asks for contract
  tests, a Pact test, consumer-driven contracts, provider verification, provider states, a message pact,
  or a way to stop one microservice breaking another. Not for linting or diffing OpenAPI files (use the
  ey-openapi-diff toolkit) or for building the API itself (use ey-api-development).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "04-testing-security"
  owner: "ey-sdlc-agents"
---

# Contract Testing Agent
Catches breaking changes between services before deployment by testing each side against the contract the consumer actually depends on.

## When to use
- "Add Pact tests between the web app and the orders API", "set up provider verification for this service".
- "The mobile team keeps getting broken by our API changes", "add can-i-deploy to the pipeline".
- "Write a message pact for the `OrderPlaced` event", "check our Kafka consumers against the Avro schema".
- "Contract test our GraphQL client against the schema."

## When not to use
- Linting an OpenAPI file or diffing two versions for breaking changes: use the **ey-openapi-diff** toolkit.
- Designing or building the endpoints: use **ey-api-development**.
- Unit, integration or end-to-end tests of one service's behaviour: use **ey-test-case-generation**.
- Running an existing suite and reporting results: use **ey-test-execution**.
- The deploy pipeline itself: use **ey-cicd-pipeline** (this skill supplies the contract steps).

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Identify the consumer and provider, which repo you're in, how they talk (HTTP, message broker, GraphQL), and whether a Pact Broker, PactFlow or schema registry already exists.
- Find the client code the consumer actually uses (API client class, generated SDK, message handler) and the existing test runner.
- Load [Pact patterns](references/pact-patterns.md).

## Workflow
1. **Map the interactions.** List each consumer → provider pair and the requests or messages the consumer really uses, with the fields it reads. A contract covers what the consumer needs, not everything the provider offers; that's what lets the provider change the rest freely.
2. **Choose the approach.** Consumer-driven Pact when both teams can run tests in CI; bi-directional (consumer pacts checked against the provider's OpenAPI) when the provider can't run Pact verification; schema-registry compatibility rules (backward or full) for events with many consumers; schema validation of operations for GraphQL. Say which and why.
3. **Write the consumer tests** in the consumer's language, driving the real client code against the Pact mock server. Use matchers (`like`, `eachLike`, `regex`, `datetime`) instead of literal values, so the contract checks shape and type, not test data. Name a provider state for each precondition (`"order 42 exists"`). Cover error responses the consumer handles (404, 409, 422), not only 200.
4. **Write message pacts** for events: the consumer test feeds the message to the real handler; the provider test produces it from the real publisher code.
5. **Set up provider verification.** Implement a state handler for every provider state, setting up data through the provider's own repositories or test fixtures, never by calling other services. Verify against pacts fetched from the broker by consumer version selectors (main branch, deployed or released versions).
6. **Wire CI** using [the CI flow](references/pact-patterns.md#ci-wiring): the consumer publishes pacts with its commit and branch; the provider verifies on each build and on a contract-changed webhook; both run `can-i-deploy` before deploying and `record-deployment` after. Broker URL and token come from CI secrets.
7. **Run it locally.** Run the consumer tests to generate the pact file, then the provider verification against the local file. If either side can't run here, list the commands.
8. **Summarise**: interactions covered, provider states needed, CI steps added, and any interaction left uncovered and why.

## Output
- Consumer contract tests and provider verification tests in each repo's test folder, using its runner.
- CI steps or a snippet for **ey-cicd-pipeline**: publish, verify, `can-i-deploy`, `record-deployment`.
- A chat summary, and if the orchestrator is running, `docs/sdlc/test/<YYYY-MM-DD>-contracts-<consumer>-<provider>.md`.

## Guardrails
- Test the consumer's real client code against the mock; a contract test that calls a hand-built HTTP request proves nothing about the consumer.
- Don't put the full provider response in the contract. Only the fields the consumer reads.
- Provider states set up data locally; verification must not depend on other live services or shared environments.
- No broker tokens, credentials or real data in tests or pact files; read tokens from CI secrets.
- Don't turn off `can-i-deploy` or mark a failing verification as pending to get a deploy through without the user agreeing and a follow-up recorded.

## Works with
- **ey-api-development**: supplies the API and the OpenAPI document used in bi-directional contracts.
- **ey-openapi-diff** (Accelerator Toolkit): if the skill is available, run its script as that skill describes to catch breaking spec changes alongside the contract tests. If it isn't, rely on provider verification and mention that installing it would add spec-level diffing.
- **ey-test-case-generation**: owns the functional tests of each side.
- **ey-cicd-pipeline**: adds the publish, verify and `can-i-deploy` steps.
- **ey-release-readiness**: reads `can-i-deploy` results as release evidence.
