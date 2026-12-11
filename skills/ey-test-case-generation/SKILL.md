---
name: ey-test-case-generation
description: >-
  Creates unit, integration and functional test cases from code and acceptance criteria in the project's
  test frameworks (JUnit 5, pytest, Jest or Vitest, NUnit or xUnit, Playwright, Apex test classes),
  covering happy paths, edge cases, negative cases and boundaries, with meaningful assertions and
  traceability tags to story IDs. Use when the user asks to write tests, add unit tests, increase
  coverage, create test cases from acceptance criteria, or write Gherkin or functional tests.
  Not for running tests or diagnosing failures (use ey-test-execution or ey-defect-resolution).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "04-testing-security"
  owner: "ey-sdlc-agents"
---

# Test Case Generation Agent
Turns code and acceptance criteria into focused, traceable tests that catch real defects in the project's own test frameworks.

## When to use
- "Write unit tests for the pricing module", "add tests for this class", "increase coverage here".
- A story has acceptance criteria and needs test cases (unit, integration, functional or Gherkin scenarios).
- New or changed code has no tests, or the coverage report shows gaps.
- An Apex class or trigger needs a test class that passes the 75% deployment rule *and* asserts behaviour.

## When not to use
- Running the suite or reporting results and coverage: use **ey-test-execution**.
- A test is failing and you need to know why: use **ey-defect-resolution**.
- Writing or refining the stories and acceptance criteria themselves: use **ey-requirements-analyst**.
- Security test cases from a threat assessment: use **ey-security-testing** first, then come back here to encode its findings as tests.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Read `testing` in the profile (`unit`, `frontend`, `e2e`, `coverage_threshold`). If it's missing, detect frameworks from the build files and existing tests, and say what you found.
- Open two or three existing tests near the target code. Copy their layout, naming, fixtures and helpers rather than inventing new ones.

## Workflow
1. **Fix the scope.** Name the classes, functions, endpoints or components under test, and the story IDs they serve (from `docs/sdlc/requirements/`, the branch name or commit messages, matched with `integrations.issue_key_pattern`). If there is no story ID, ask once; if there still isn't one, tag with the module name and say so.
2. **Find the gaps first.** If a coverage report exists, run **ey-coverage-gap-report** (see *Works with*) and target uncovered lines and branches. Otherwise read the code and list its branches, error paths and side effects.
3. **Design the cases before writing code.** For each unit, apply the techniques in [test design techniques](references/test-design-techniques.md): equivalence partitions, boundary values, decision tables for rule-heavy logic and state transitions for workflows. Map every acceptance criterion to at least one case. Write the list into the test plan so a reviewer can see what is and isn't covered.
4. **Choose the level.** Unit tests for pure logic, integration tests where the value is in the wiring (database, HTTP, message broker, Salesforce DML and triggers), and functional or end-to-end tests (Playwright, Gherkin) only for the critical user journeys. Prefer more tests low in the pyramid; they are faster and fail closer to the cause.
5. **Write the tests** following [the patterns for each framework](references/test-patterns-by-framework.md):
   - Arrange, Act, Assert, with one behaviour per test and a name that states the scenario and the expected outcome.
   - Every test asserts something meaningful about outputs, state or interactions. "No exception thrown" alone is not an assertion.
   - Mock only at boundaries (network, clock, file system, third-party SDKs, other services). Don't mock the class under test or simple value objects.
   - Tag each test with its story ID (`@Tag("STORY-12")`, `@pytest.mark.story("STORY-12")`, `// STORY-12` in the title or a comment) so **ey-traceability-matrix** can link it.
   - Keep tests deterministic: fixed clocks and seeds, no real network, no ordering dependencies between tests.
   - Apex: create data in `@TestSetup` or a test data factory, wrap the action in `Test.startTest()` / `Test.stopTest()`, never use `SeeAllData=true`, include a 200-record bulk test for triggers and batch logic, and test as a restricted user with `System.runAs` where sharing or FLS matters.
6. **Check them.** Compile or lint the new tests. If you can run them, run only the new files (or hand off to **ey-test-execution**). A new test against existing code should pass; if it fails, you've either found a defect or misread the behaviour. Report it rather than bending the assertion to match.
7. **Write the test plan** from the template and summarise in chat: cases added by level, criteria covered, gaps left and why.

## Output
- Test source files in the project's test folders (`paths.tests` or the framework default), following its naming conventions.
- `docs/sdlc/test-plans/<story-id-or-module>.md`, using [assets/test-plan-template.md](assets/test-plan-template.md), with the criterion-to-test mapping.

## Guardrails
- Don't change production code to make it testable without asking. Suggest the seam instead (an injected clock, an interface at the boundary).
- Never weaken or delete existing tests or assertions to fit new ones.
- No assertion-free tests, no `sleep`-based waits, no tests that depend on execution order or on real external services.
- Use synthetic test data only: no real customer data, credentials or production record IDs. Build secret-like fixtures at runtime from fragments.
- Apex: never `SeeAllData=true`, and never hardcode record IDs.

## Works with
- **ey-coverage-gap-report** (Accelerator Toolkit): if the `ey-coverage-gap-report` skill is available, run its script as that skill describes and include the results to choose targets. If it isn't, continue with a manual read of the code and mention that installing it would add deterministic coverage-gap analysis.
- **ey-traceability-matrix** (Accelerator Toolkit): if the skill is available, run its script as that skill describes after writing tests to confirm every story now has tests. If it isn't, continue with the mapping table in the test plan and mention that installing it would add deterministic traceability evidence.
- **ey-test-execution**: runs the new tests and reports results and coverage.
- **ey-requirements-analyst**: the source of acceptance criteria and story IDs.
