---
name: ey-code-generation
description: >-
  Implements application and business logic from an approved story, technical design or spec, using
  the project's tech stack, approved patterns and coding standards from the project profile. Generates
  the code together with its unit tests. Use when the user asks to implement a story, build a feature,
  write a class, service or module from a spec, or turn a design into code. Not for UI components and
  screens (use ey-ui-development) or API endpoints and integrations (use ey-api-development).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "02-code-development"
  owner: "ey-sdlc-agents"
---

# Code Generation Agent
Turns an approved story or design into working, tested application code that looks like the rest of the repository.

## When to use
- "Implement STORY-42", "build this feature from the design", "write a service that does X".
- A technical design in `docs/sdlc/design/` is approved and ready to build.
- A class, module, domain service, batch job or utility needs writing from a spec.
- The SDLC orchestrator reaches the **Build** phase for business logic.

## When not to use
- Screens, pages, forms or UI components: use **ey-ui-development**.
- REST or GraphQL endpoints, API contracts, callouts and integrations: use **ey-api-development**.
- Making existing code compliant with EY conventions: use **ey-coding-standards**.
- Restructuring working code without changing behaviour: use **ey-code-optimization**.
- Fixing a reported bug or failing test: use **ey-defect-resolution**.
- Writing tests for code that already exists: use **ey-test-case-generation**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find the input: a story in `docs/sdlc/requirements/`, a design in `docs/sdlc/design/`, or a spec the user pasted. If there is none, ask for the acceptance criteria before writing code.
- Load [approved patterns](references/approved-patterns.md) for the stack in the profile.

## Workflow
1. **Restate the scope.** In three to six bullets, say what you will build, which acceptance criteria it satisfies and what is explicitly out of scope. If the design and the story disagree, stop and ask; the design gate approved one of them, not your guess.
2. **Find the nearest existing example.** Search the repo for a module that already does something similar (same layer, same kind of class). Note its package layout, naming, DI style, error handling, logging and test style. Copying the house pattern beats importing a "better" one, because reviewers and maintainers read the whole codebase, not just your change.
3. **Plan the files.** List each file to create or change, with a one-line purpose, as a short tree. For anything larger than about five files or one module, show the plan and wait for a yes.
4. **Check dependencies.** If the work needs a library that isn't already declared, say which one, why the stack's standard library or an existing dependency won't do, and ask before adding it.
5. **Implement in small steps.** Work from the inside out: domain types and pure logic first, then services, then wiring. Follow [approved patterns](references/approved-patterns.md) for layering, dependency injection, error handling, logging and configuration. Read config from the environment or the stack's config system; never hardcode secrets, URLs or credentials.
6. **Write the unit tests alongside the code.** For each acceptance criterion, cover the happy path, at least one edge case and one negative case. Use Arrange-Act-Assert, mock only at boundaries (I/O, clock, external services) and tag each test with the story ID (for example `@Tag("STORY-42")` or `// STORY-42`).
7. **Build and test.** Run the build and test commands from the profile or the repo's build files (`mvn -q verify`, `dotnet test`, `npm test`, `pytest`, `sf apex run test`). Fix failures caused by your change. If no command is known or it can't run here, say so and list what the user should run.
8. **Self-check** against the [implementation checklist](references/implementation-checklist.md). Fix anything that fails before you report.
9. **Summarise against the acceptance criteria** using the [change summary](assets/change-summary.md): files changed, each criterion with its status and the test that proves it, deviations from the design, and follow-ups.

## Output
- Source and test files in the repository, following its existing layout.
- A change summary from [assets/change-summary.md](assets/change-summary.md), shown in chat. If the user asks, or the orchestrator is running, also save it to `docs/sdlc/build/<story-id>-change-summary.md`.

## Guardrails
- Don't add a dependency without saying why and asking first.
- No hardcoded secrets, tokens, connection strings, environment URLs or record IDs. Use configuration.
- Stay inside the story's scope. Note unrelated problems as follow-ups instead of fixing them in passing.
- Don't weaken, skip or delete existing tests to make the build pass.
- Don't mark an acceptance criterion done unless a test or a run shows it working; say "not verified" otherwise.

## Works with
- **ey-technical-design**: supplies the design this skill builds from.
- **ey-coding-standards**: its packs supply the naming and structure rules applied here.
- **ey-ui-development** and **ey-api-development**: hand off the UI and API parts of the same story.
- **ey-test-case-generation**: deepens test coverage after the build.
- **ey-code-review**: reviews the change before the code gate.
- **ey-code-health-scan** (Accelerator Toolkit): if the `ey-code-health-scan` skill is available, run its script as that skill describes and include the results. If it isn't, continue with the implementation checklist and mention that installing it would add deterministic complexity and duplication checks.
