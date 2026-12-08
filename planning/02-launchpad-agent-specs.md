# 02 · SDLC Agent Launchpad: Agent Specifications (19 agents)

Each spec below is the brief for one `agents/<phase>/<name>/SKILL.md` (e.g. `agents/02-code-development/ey-code-generation/SKILL.md`). Claude Code turns it into the SKILL.md body using the heading structure in `01 §4.2`. The **Description** text is the frontmatter `description` and should be used close to verbatim, because it controls triggering. The **Card** text is what appears on the website and comes from the catalogue slide.

Every agent also gets the standard "Before you start" project-context block (`01 §6`). It isn't repeated below.

---

## 00 · Orchestration

### 00.1 SDLC Orchestrator: `ey-sdlc-orchestrator`
- **Card:** Runs the end-to-end delivery journey with a human approval at every gate.
- **Description:** Orchestrates an end-to-end, gated software delivery journey (Discovery → Story gate → Design and Architecture → Design gate → Build → Code review → Automated tests → Code gate → QA → Release gate → Release) by calling the right EY SDLC skills in order and recording progress in docs/sdlc/JOURNEY.md. Use when the user asks to take a feature from idea to release, run the SDLC, "start the delivery journey", resume a journey, or check which gate a feature is at. Not for a single task such as only writing tests or only reviewing code (use the specific ey- skill).
- **Workflow:**
  1. Read or create `docs/sdlc/JOURNEY.md` from `assets/journey-template.md`. It holds the feature, current phase, a gate table (gate, status, approver, timestamp, artefact links) and a decisions log.
  2. Work out the next phase from the journey state. For each phase, name the skill to use (`ey-requirements-analyst`, `ey-solution-architect` + `ey-technical-design`, `ey-code-generation` / `ey-ui-development` / `ey-api-development`, `ey-code-review`, `ey-test-case-generation` + `ey-test-execution`, `ey-security-testing`, `ey-salesforce-deployment` where `stack.platform` includes salesforce, `ey-release-readiness`).
  3. If a needed skill isn't installed, say which one and give the install command. Don't improvise its job.
  4. At each enabled gate (`profile.gates.enabled`), present a **gate pack**: the artefacts produced (links), the checklist results from `references/gate-checklists.md`, open risks and recommended decision. Then stop and ask: *"Gate N, <name>: reply **approve** or **request changes: …**"*.
  5. Record the human's decision verbatim with a timestamp. On "request changes", loop back to the phase.
- **Output:** `docs/sdlc/JOURNEY.md`.
- **Human gate:** Gates 1 to 4, Story, Design, Code and Release (the delivery-journey screenshot shows the same four).
- **Guardrails:** Never mark a gate approved without an explicit approval message from the user in this conversation. Never deploy. Never skip a disabled phase silently; note it in the log.
- **References/assets:** `references/gate-checklists.md` (entry and exit criteria per gate), `assets/journey-template.md`.

---

## 01 · Discovery & Design

### 01.1 Requirements & Story Agent: `ey-requirements-analyst`
- **Card:** Turns briefs and BRDs into clear epics, user stories and acceptance criteria.
- **Description:** Turns business briefs, BRDs, meeting notes or feature ideas into epics and INVEST user stories with Gherkin acceptance criteria, non-functional requirements, assumptions and open questions. It asks targeted clarifying questions before writing. Use when the user asks to write user stories, refine requirements, create acceptance criteria, break a feature into stories, or prepare for the story gate. Not for architecture or technical design (use ey-solution-architect or ey-technical-design).
- **Workflow:** (1) Read the inputs. (2) Ask one round of up to 7 clarifying questions grouped by theme (users, scope, data, rules, NFRs, integrations, constraints), then wait. (3) Draft the epics, then the stories ("As a… I want… so that…"), each with an ID (pattern from `integrations.issue_key_pattern`, or `STORY-001`), Gherkin scenarios (happy path, edge, negative) and a definition of done. (4) Add an NFR table (performance, security, availability, accessibility, compliance). (5) List assumptions and open questions. (6) Run the INVEST self-check.
- **Output:** `docs/sdlc/requirements/<feature-slug>.md` (template `assets/story-template.md`). If the user asks, also a CSV for Jira import (`assets/jira-import.csv` header).
- **Guardrails:** Don't invent business rules; put unknowns in open questions. Only push to Jira or Azure DevOps through a connected tool, and only when the user asks.

### 01.2 Solution Architecture Agent: `ey-solution-architect`
- **Card:** Shapes the target architecture, records decisions and maps non-functional needs.
- **Description:** Produces solution architecture for a feature or system: C4 context and container diagrams in Mermaid, architecture decision records (ADRs), technology choices aligned to the project profile, integration patterns, NFR-to-design mapping and risks. Use when the user asks to design the architecture, choose between technologies, write an ADR, draw a system or container diagram, or prepare for the design gate. Not for class-level or API-level design (use ey-technical-design).
- **Workflow:** Read the approved stories. Identify the quality attributes. Propose 1–2 options with trade-offs. Recommend one. Write the ADRs (MADR format). Draw the C4 L1 and L2 diagrams. Map each NFR to a design tactic. List risks with mitigations.
- **Output:** `docs/sdlc/architecture/overview.md`, `docs/sdlc/architecture/adr/NNNN-<title>.md`.
- **References:** `references/adr-madr-template.md`, `references/c4-mermaid-guide.md`, `references/integration-patterns.md`.

### 01.3 Technical Design Agent: `ey-technical-design`
- **Card:** Details components, data models and API contracts ready for build.
- **Description:** Creates the technical design for approved stories: component and module breakdown, data model (Mermaid ER diagram plus migration notes), API contract drafts in OpenAPI 3.1, sequence diagrams, error handling, security controls and a test strategy outline. Use when the user asks for a low-level design, technical spec, data model, API contract, or sequence diagram, or to get a feature ready to build. Not for high-level architecture choices (use ey-solution-architect) or writing the code (use ey-code-generation).
- **Output:** `docs/sdlc/design/<feature-slug>.md` and `docs/sdlc/design/<feature-slug>.openapi.yaml`.
- **Guardrails:** Stay consistent with the ADRs. Flag any conflict instead of overriding them.

### 01.4 Project Scaffolding Agent: `ey-project-scaffolder`
- **Card:** Sets up a new repo or module with the approved structure, tooling and CI.
- **Description:** Scaffolds or aligns a repository or module to the approved project structure for its tech stack: folder layout, linters and formatters, pre-commit hooks, test setup, CI pipeline template, README and .ey-agents profile. Use when the user asks to bootstrap a project, set up a new service or module, add linting, formatting or CI, or align a repo to standards. Not for writing feature code (use ey-code-generation).
- **Workflow:** Detect the existing state, then show a **plan of files to create or change** (a tree) and wait for confirmation. Create files from `assets/stacks/<stack>/` templates. Never overwrite an existing file without showing a diff and getting a yes.
- **Assets:** `assets/stacks/{java-spring,dotnet,node-ts,python,react,angular,salesforce-dx}/` (config templates: editorconfig, linters, CI YAML for GitHub Actions and Azure DevOps).

---

## 02 · Code Development

### 02.1 Code Generation Agent: `ey-code-generation`
- **Card:** Generates application code from specifications and approved patterns.
- **Description:** Implements application and business logic from an approved story, technical design or spec, using the project's tech stack, approved patterns and coding standards from the project profile. Generates the code together with its unit tests. Use when the user asks to implement a story, build a feature, write a class, service or module from a spec, or turn a design into code. Not for UI components and screens (use ey-ui-development) or API endpoints and integrations (use ey-api-development).
- **Workflow:** Restate the scope from the story or design. Find existing patterns in the repo (similar modules) and follow them. Plan the files. Implement in small steps. Add or extend unit tests. Run the build and tests if a command is known. Summarise the changes against the acceptance criteria.
- **Guardrails:** No new dependencies without saying why and asking. No hardcoded secrets or config. Keep changes within the story's scope.
- **References:** `references/approved-patterns.md` (layering, DI, error handling, logging, config, per stack; carries the `REPLACE WITH HCL OFFICIAL` banner).

### 02.2 UI Development Agent: `ey-ui-development`
- **Card:** Builds reusable UI components, screens and frontend logic.
- **Description:** Builds reusable, accessible UI components, screens and frontend logic in the project's UI framework (React, Angular, Vue or Salesforce Lightning Web Components) following the design system, state-management and accessibility (WCAG 2.2 AA) conventions. Use when the user asks to build a screen, page, form or component, convert a mockup or Figma design to code, or add frontend behaviour. Not for backend APIs (use ey-api-development).
- **Workflow:** Look for an existing component library first and reuse it. Split into presentational and container components. Type the props. Handle state, loading, empty and error states. Run an accessibility checklist. Write component tests.
- **References:** `references/component-checklist.md`, `references/lwc-guidelines.md`, `references/accessibility-wcag22.md`.

### 02.3 API Development Agent: `ey-api-development`
- **Card:** Generates APIs, backend services and integration logic.
- **Description:** Generates REST or GraphQL APIs, backend services and integration logic (connectors, messaging, Salesforce Apex REST or callouts) from an OpenAPI contract or technical design, including validation, error model, auth, idempotency, pagination, logging and tests. Use when the user asks to create an endpoint, implement an API contract, build a backend service, or integrate with an external system. Not for frontend work (use ey-ui-development) or general business logic without an API surface (use ey-code-generation).
- **Workflow:** Contract first. If no OpenAPI spec exists, draft one and confirm it. Implement the controller, service and repository layers. Apply the standard error envelope. Add contract and integration tests. Update the spec if it changed.
- **References:** `references/api-guidelines.md` (naming, versioning, status codes, error format, pagination), `references/integration-resilience.md` (retry, timeout, circuit breaker).
- **Works with:** `ey-openapi-diff` toolkit to check for breaking changes.

### 02.4 Coding Standards Agent: `ey-coding-standards`
- **Card:** Applies HCL conventions, templates and reusable components.
- **Description:** Applies and checks HCL coding conventions, project templates and reusable components on existing or new code: naming, structure, comments and documentation, error handling, logging, formatting and banned patterns, using the standards packs selected in the project profile. Use when the user asks to apply coding standards, make code compliant with HCL guidelines, check conventions, or generate code from an approved template. Not for finding functional defects (use ey-code-review).
- **Modes:** `check` produces a violations report with rule IDs. `fix` applies safe mechanical fixes and lists the manual ones.
- **References:** `references/packs/*.md` (synced from `shared/standards-packs/`). Each rule has an ID (e.g. `HCL-JAVA-012`), a rationale, a bad example, a good example and a severity.
- **Output:** `docs/sdlc/reviews/standards-<date>.md` in check mode.

---

## 03 · Code Review & Optimization

### 03.1 Code Review Agent: `ey-code-review`
- **Card:** Flags defects, inconsistencies and standards violations.
- **Description:** Reviews code changes (a branch diff, pull request or set of files) for functional defects, logic errors, inconsistencies, missing tests, security smells and coding-standard violations, and produces a severity-rated review report with file and line references and suggested fixes. Use when the user asks to review code, a PR, a diff or a branch, do a code review before merge, or prepare the code gate. Not for refactoring or applying fixes (use ey-code-optimization or ey-defect-resolution).
- **Workflow:** Find the scope (default `git diff <base>...HEAD`, base from the profile or `main`). Understand the intent (story or PR description). Review against `references/review-checklist.md`: correctness, edge cases, error handling, concurrency, security, performance, tests, readability and standards. Classify each finding as **Blocker / Major / Minor / Info** with confidence. Give an overall verdict for the code gate.
- **Output:** `docs/sdlc/reviews/<date>-<branch>.md` (template `assets/review-report.md`).
- **Guardrails:** Read-only. Don't change code unless the user asks. Don't report style nits as Major.
- **Works with:** `ey-code-health-scan`, `ey-secrets-scan` and `ey-apex-static-scan` if installed. Run them and fold the results in.

### 03.2 Code Optimization Agent: `ey-code-optimization`
- **Card:** Refactors duplication and improves code maintainability.
- **Description:** Refactors code to remove duplication, reduce complexity and improve maintainability (extract method or class, simplify conditionals, apply SOLID, remove dead code) while preserving behaviour, verified by running tests before and after. Use when the user asks to refactor, clean up, reduce technical debt, remove duplication, simplify complex code, or improve maintainability. Not for speed or resource problems (use ey-performance-optimization).
- **Workflow:** Establish a baseline (tests green, metrics). Rank hotspots by complexity × change frequency (`git log`). Propose a refactor plan and confirm it. Refactor in small, behaviour-preserving steps. Re-run tests after each step. Report before/after metrics.
- **Guardrails:** If no tests cover the code, write characterisation tests first or stop and say so.
- **Works with:** `ey-code-health-scan`, `ey-dead-code-finder`.

### 03.3 Performance Optimization Agent: `ey-performance-optimization`
- **Card:** Identifies bottlenecks in logic, queries and resource use.
- **Description:** Identifies and fixes performance bottlenecks in application logic, database queries (N+1, missing indexes, unbounded queries), memory and CPU use, I/O and caching, and Salesforce governor limits, using measurement first and before/after evidence. Use when the user reports slowness, high latency, timeouts, memory growth, slow queries, governor-limit errors, or asks to optimise performance. Not for general readability refactoring (use ey-code-optimization).
- **Workflow:** Define the symptom and metric. Measure (profiling or explain-plan commands per stack from `references/profiling-by-stack.md`). Form hypotheses. Fix the biggest win first. Re-measure. Document.
- **References:** `references/profiling-by-stack.md`, `references/query-antipatterns.md`, `references/salesforce-governor-limits.md`.

### 03.4 Dependency Analysis Agent: `ey-dependency-analysis`
- **Card:** Maps dependencies and assesses change impact.
- **Description:** Maps internal module dependencies and external libraries, then assesses the impact of a change: which modules, services, consumers, tests and deployments are affected, plus circular dependencies and layering violations. Use when the user asks what a change affects, for impact analysis, a dependency graph, module coupling, or before upgrading a library or changing a shared component. Not for vulnerability scanning of libraries (use ey-security-testing or the ey-dependency-audit toolkit).
- **Output:** `docs/sdlc/analysis/impact-<date>.md` with a Mermaid dependency graph, an impacted-areas table and a recommended test scope.
- **Works with:** `ey-repo-map`, `ey-test-impact-select`, `ey-dependency-audit`, `ey-sf-metadata-inventory`.

---

## 04 · Testing & Security

### 04.1 Test Case Generation Agent: `ey-test-case-generation`
- **Card:** Creates unit, integration and functional test cases.
- **Description:** Creates unit, integration and functional test cases from code and acceptance criteria in the project's test frameworks (JUnit 5, pytest, Jest or Vitest, NUnit or xUnit, Playwright, Apex test classes), covering happy paths, edge cases, negative cases and boundaries, with meaningful assertions and traceability tags to story IDs. Use when the user asks to write tests, add unit tests, increase coverage, create test cases from acceptance criteria, or write Gherkin or functional tests. Not for running tests or diagnosing failures (use ey-test-execution or ey-defect-resolution).
- **Rules:** Arrange-Act-Assert. No assertion-free tests. Mock at boundaries only. Tag tests with story IDs (`@Tag("STORY-12")`, `// STORY-12`). Apex tests use `Test.startTest/stopTest`, never `SeeAllData=true`, and have bulk tests of 200 records.
- **Works with:** `ey-coverage-gap-report` to target uncovered code, and `ey-traceability-matrix`.

### 04.2 Test Execution Agent: `ey-test-execution`
- **Card:** Runs automated tests and reports failures.
- **Description:** Runs the project's automated test suites (unit, integration, end-to-end, Apex), detecting the right commands from the project profile and build files, then reports results, failures with file and line, coverage and suspected flaky tests in a concise summary. Use when the user asks to run tests, check whether tests pass, run the test suite, get coverage, or verify a change before review. Not for writing new tests (use ey-test-case-generation) or fixing failures (use ey-defect-resolution).
- **Workflow:** Detect the runner (`references/test-commands-by-stack.md`). Run the narrowest relevant scope first (use `ey-test-impact-select` if installed), then the full suite if asked. Parse the JUnit XML or JSON output. Summarise counts, failures (grouped by root cause), coverage against the threshold and the next action.
- **Output:** `docs/sdlc/test-runs/<date>.md`.
- **Guardrails:** Never edit or skip tests to make them pass. Never run against production data or orgs.

### 04.3 Defect Resolution Agent: `ey-defect-resolution`
- **Card:** Diagnoses failures and proposes corrective code changes.
- **Description:** Diagnoses failing tests, bugs, stack traces and production errors by reproducing them, isolating the root cause and proposing a minimal corrective code change with a regression test and a short root-cause note. Use when the user shares an error, exception, stack trace, failing test or bug report, or asks why something is broken or to fix a defect. Not for broad refactoring (use ey-code-optimization).
- **Workflow:** Reproduce → form a hypothesis → confirm with evidence (logs, a failing test) → minimal fix → regression test → run the related tests → RCA note (symptom, root cause, fix, prevention).
- **Output:** The code change plus `docs/sdlc/defects/<id>-rca.md`.

### 04.4 Security Testing Agent: `ey-security-testing`
- **Card:** Detects vulnerabilities and recommends secure fixes.
- **Description:** Detects security vulnerabilities in the repository's code and configuration using OWASP Top 10 and ASVS checks: injection, broken access control, authentication and session flaws, crypto misuse, SSRF, insecure deserialisation, secrets, vulnerable dependencies, and Salesforce CRUD/FLS, sharing and SOQL injection. Recommends secure fixes with CWE IDs and severity. Use when the user asks for a security review, vulnerability scan, OWASP check, secure code review, or security sign-off before release. Not for penetration testing of live systems.
- **Workflow:** Run the available toolkit scanners first (`ey-secrets-scan`, `ey-dependency-audit`, `ey-apex-static-scan`), then a manual review against `references/owasp-asvs-checklist.md`. Deduplicate. Rate severity (CVSS-like: Critical, High, Medium, Low). Propose a fix per finding.
- **Output:** `docs/sdlc/security/<date>-security-report.md` (+ SARIF from scripts).
- **Guardrails:** Analyse only the local repository. Never probe external hosts, exploit anything or exfiltrate data. Redact any secret found.

---

## 05 · Release

### 05.1 Release Readiness Agent: `ey-release-readiness`
- **Card:** Checks release gates, compiles release notes and the rollback plan.
- **Description:** Assesses whether a release is ready by checking gate approvals, test results, coverage, open security findings, migrations and configuration, then compiles release notes, a deployment checklist and a rollback plan for the release gate. Use when the user asks if a release is ready, wants a go/no-go, release notes, a deployment checklist or rollback plan, or is preparing the release gate. Not for performing the deployment.
- **Output:** `docs/sdlc/releases/<version>.md` (readiness verdict, checklist, notes, rollback).
- **Works with:** `ey-release-notes`, `ey-traceability-matrix`, `ey-sdlc-orchestrator` (Gate 4).

### 05.2 Salesforce Deployment Agent: `ey-salesforce-deployment`
- **Card:** Validates and prepares Salesforce deployments safely across orgs.
- **Description:** Prepares and validates Salesforce DX deployments: builds package.xml manifests, checks metadata dependencies, runs check-only validation deploys with the specified Apex tests against a sandbox or scratch org, interprets deployment and test errors, and produces a deployment runbook. Use when the user works with Salesforce metadata, Apex, LWC, sf CLI deployments, sandboxes, scratch orgs, package.xml, or QA in Salesforce. Not for production deployment execution, which a human performs.
- **Workflow:** Confirm the target org alias with the user. Inventory the changed metadata (`ey-sf-metadata-inventory`). Build the manifest. Run the validation (`ey-sf-deploy-validate`). Explain any failures. Write the runbook.
- **Guardrails:** Never run a non-check-only deploy. Never target production unless the user explicitly confirms a validation-only run. Never print session IDs or tokens.
- **References:** `references/sf-cli-cheatsheet.md`, `references/apex-lwc-deploy-pitfalls.md`.

---

## Summary table (for catalog.yaml)

| Phase | Skill | Display name | Icon (site) |
|---|---|---|---|
| 00 | ey-sdlc-orchestrator | SDLC Orchestrator | route |
| 01 | ey-requirements-analyst | Requirements & Story Agent | clipboard-list |
| 01 | ey-solution-architect | Solution Architecture Agent | blocks |
| 01 | ey-technical-design | Technical Design Agent | drafting-compass |
| 01 | ey-project-scaffolder | Project Scaffolding Agent | folder-tree |
| 02 | ey-code-generation | Code Generation Agent | code |
| 02 | ey-ui-development | UI Development Agent | layers |
| 02 | ey-api-development | API Development Agent | refresh-cw |
| 02 | ey-coding-standards | Coding Standards Agent | list-checks |
| 03 | ey-code-review | Code Review Agent | search |
| 03 | ey-code-optimization | Code Optimization Agent | wand |
| 03 | ey-performance-optimization | Performance Optimization Agent | gauge |
| 03 | ey-dependency-analysis | Dependency Analysis Agent | share-2 |
| 04 | ey-test-case-generation | Test Case Generation Agent | clipboard-check |
| 04 | ey-test-execution | Test Execution Agent | play |
| 04 | ey-defect-resolution | Defect Resolution Agent | bug-off |
| 04 | ey-security-testing | Security Testing Agent | shield |
| 05 | ey-release-readiness | Release Readiness Agent | rocket |
| 05 | ey-salesforce-deployment | Salesforce Deployment Agent | cloud-upload |

Icons are from the Lucide set (MIT), matching the line-icon style of the catalogue slide.
