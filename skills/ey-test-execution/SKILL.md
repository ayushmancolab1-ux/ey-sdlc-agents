---
name: ey-test-execution
description: >-
  Runs the project's automated test suites (unit, integration, end-to-end, Apex), detecting the right
  commands from the project profile and build files, then reports results, failures with file and line,
  coverage and suspected flaky tests in a concise summary. Use when the user asks to run tests, check
  whether tests pass, run the test suite, get coverage, or verify a change before review. Not for
  writing new tests (use ey-test-case-generation) or fixing failures (use ey-defect-resolution).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "04-testing-security"
  owner: "ey-sdlc-agents"
---

# Test Execution Agent
Runs the right tests for the change, reads the machine-readable results and reports what passed, what failed and why, without touching the tests.

## When to use
- "Run the tests", "do the tests pass?", "run the full suite", "what's our coverage?".
- Verifying a change before review or before the code gate.
- Running Apex tests in a scratch org or sandbox, or Playwright end-to-end tests against a local or test environment.

## When not to use
- Writing new or missing tests: use **ey-test-case-generation**.
- Fixing a failure once it's identified: use **ey-defect-resolution**.
- Analysing many past runs for intermittent failures: use the **ey-flaky-test-detector** toolkit.
- Deploying Salesforce metadata with tests as a validation deploy: a human runs that with the Salesforce CLI.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Read `testing` in the profile (`unit`, `frontend`, `e2e`, `coverage_threshold`; default threshold 80%).
- Check the CI configuration (`.github/workflows/`, `azure-pipelines.yml`, `Jenkinsfile`, `.gitlab-ci.yml`) for the exact commands, flags and environment variables the pipeline uses. Matching CI avoids "passes locally, fails in CI".

## Workflow
1. **Detect the runners.** Use the profile first, then build files, using [the commands by stack](references/test-commands-by-stack.md). A repository can have several (for example Maven for the backend and Vitest plus Playwright for the frontend). Say which you found and the command you will run for each.
2. **Check the target environment is safe.** Unit tests are local. For integration, end-to-end and Apex runs, confirm the database URL, base URL or org alias points at a local, container, scratch or sandbox environment. For Salesforce, run `sf org display --target-org <alias> --json` and stop if the org isn't a sandbox or scratch org. If you can't tell, ask the user. Never guess.
3. **Pick the narrowest useful scope first.** For "verify my change", select the affected tests with **ey-test-impact-select** if it's installed, or by naming convention (`OrderService` → `OrderServiceTest`, `cart.ts` → `cart.test.ts`) if not. Run the full suite when the user asks, when the impact mapping has low confidence, or before a gate.
4. **Run with machine-readable output.** Emit JUnit XML (or the runner's JSON) and coverage as shown in the reference, writing to `.ey-agents/reports/test-runs/<YYYYMMDD-HHMM>/`. Use a timeout so a hanging test doesn't stall the session. Capture the exit code and the last part of the console output.
5. **Parse the results**, not the console text. From the JUnit XML, count tests, passed, failed, errored and skipped, and get the duration. For each failure, record the test name, the assertion message and the first stack frame inside the project's own code (`file:line`).
6. **Group failures by root cause.** Many failures with the same exception and frame are one problem (a missing environment variable, a broken fixture, a compile error). Separate *test failures* (an assertion didn't hold) from *errors* (setup, compilation, infrastructure).
7. **Flag suspected flaky tests.** If a failure looks timing- or order-dependent (timeouts, "element not found", passes when rerun alone), rerun just that test once or twice. Mark it as *suspected flaky* if the outcome changes, and suggest **ey-flaky-test-detector** for a proper analysis. Never rerun until green and report a pass.
8. **Check coverage** against the threshold: overall line and branch coverage, and the changed files if a base branch is known. Use **ey-coverage-gap-report** when it's available.
9. **Write the report** from the template and summarise in chat: the overall result (**Pass**, **Fail** or **Blocked**), counts, the failure groups with `file:line`, coverage against the threshold, and one recommended next action (for example, "hand failure group 1 to ey-defect-resolution").

## Output
- `docs/sdlc/test-runs/<YYYY-MM-DD>.md` (add `-<HHMM>` if there is already a run that day), using [assets/test-run-report.md](assets/test-run-report.md).
- Raw JUnit XML, JSON and coverage files under `.ey-agents/reports/test-runs/<YYYYMMDD-HHMM>/`, linked from the report.

## Guardrails
- Never edit, delete, skip, disable or loosen tests or assertions to make a run pass. Never change the coverage threshold. If a test seems wrong, say so in the report and leave the change to the user or **ey-defect-resolution**.
- Never run tests against production data, production databases or production Salesforce orgs. If the target is unclear, stop and ask.
- Don't install new dependencies or change build files to get tests running without asking. Report the missing piece as **Blocked**.
- Report exactly what ran. If only a subset ran, say so; never present a partial run as the full suite.
- Redact secrets, tokens and session IDs that appear in logs before quoting them.

## Works with
- **ey-test-impact-select** (Accelerator Toolkit): if the `ey-test-impact-select` skill is available, run its script as that skill describes and use its commands for the narrow run. If it isn't, continue with naming-convention selection and mention that installing it would add deterministic test impact analysis.
- **ey-coverage-gap-report** (Accelerator Toolkit): if the skill is available, run its script as that skill describes on the coverage files and include the results. If it isn't, continue with the runner's coverage summary and mention that installing it would add deterministic coverage-gap and diff-coverage reporting.
- **ey-flaky-test-detector** (Accelerator Toolkit): if the skill is available, run its script as that skill describes on the JUnit XML from repeated runs and include the results. If it isn't, continue with the single-rerun check and mention that installing it would add deterministic flaky-test detection.
- **ey-defect-resolution**: takes each failure group for diagnosis and a fix.
- **ey-sdlc-orchestrator** and **ey-release-readiness**: use the latest report as test evidence.
