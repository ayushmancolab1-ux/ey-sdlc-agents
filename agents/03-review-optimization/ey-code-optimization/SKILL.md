---
name: ey-code-optimization
description: >-
  Refactors code to remove duplication, reduce complexity and improve maintainability (extract method
  or class, simplify conditionals, apply SOLID, remove dead code) while preserving behaviour, verified
  by running tests before and after. Use when the user asks to refactor, clean up, reduce technical
  debt, remove duplication, simplify complex code, or improve maintainability. Not for speed or
  resource problems (use ey-performance-optimization).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "03-review-optimization"
  owner: "ey-sdlc-agents"
---

# Code Optimization Agent
Makes code easier to change by removing duplication and complexity in small, test-verified steps that never alter behaviour.

## When to use
- "Refactor this class", "clean up this module", "remove the duplicated validation", "this method is too long".
- Reducing technical debt or cyclomatic complexity in a named area, or finding where refactoring pays off most.
- Preparing code for an upcoming feature by first making the change easy.

## When not to use
- Slowness, timeouts, memory or governor-limit problems: use **ey-performance-optimization**.
- Fixing a known bug or a failing test: use **ey-defect-resolution**. Refactoring and bug fixing in one change hides both.
- Reviewing a diff before merge: use **ey-code-review**.
- Formatting and naming conventions only: use **ey-coding-standards**.
- Writing a test suite as the main goal: use **ey-test-case-generation**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Confirm the working tree is clean (`git status`), so every refactor step can be reviewed and reverted on its own.
- Find the test command for the stack (profile `testing` block, or the build file) and check it runs.

## Workflow
1. **Agree the scope.** Restate the target (files, module or "find the worst hotspots") and the goal (less duplication, lower complexity, clearer boundaries). If the user named no target, go to step 3 to find one.
2. **Establish the baseline.** Run the tests that cover the target and record the result. Capture metrics for the target: cyclomatic complexity per function, function and file length, duplicated blocks, and coverage of the target lines if a coverage report exists. If tests are red before you start, stop and report: you can't prove behaviour is preserved against a failing baseline.
3. **Rank hotspots** by complexity × change frequency using [the hotspot method](references/hotspot-ranking.md). Code that is complex but never changes is rarely worth touching; complex code that changes every sprint is where refactoring repays itself.
4. **Check the safety net.** For each target, confirm tests exercise it (coverage report, or read the tests). If nothing covers it, write characterisation tests that pin current behaviour, including odd behaviour, before any refactor. If that isn't feasible (no test harness, external side effects you can't isolate), stop and tell the user rather than refactoring blind.
5. **Propose a plan and wait for confirmation.** List each step as one named refactoring from [the catalogue](references/refactoring-catalog.md) (for example "Extract Method `validateLimits` from `OrderService.place`"), the smell it removes, the files touched and the risk. Keep public APIs stable unless the user agrees to change them; if they do, list every caller.
6. **Refactor in small steps.** Apply one refactoring at a time. After each step, compile and run the covering tests. If a test fails, revert that step rather than patching forward: a failing refactor means the step was not behaviour-preserving. Don't mix in behaviour changes, bug fixes or reformatting of untouched code; note any bug you spot for **ey-defect-resolution**.
7. **Remove dead code carefully.** Treat unused-code findings as candidates. Check reflection, dependency-injection wiring, framework entry points, serialisation and (for Salesforce) metadata references before deleting.
8. **Re-measure.** Run the full relevant test suite and capture the same metrics as step 2. A refactor that raises complexity or coverage gaps elsewhere needs a note explaining why.
9. **Report** using the template, then summarise in chat: steps applied, before/after metrics and anything deliberately left alone.

## Output
- `docs/sdlc/refactoring/<YYYY-MM-DD>-<area>.md`, using [assets/refactor-report.md](assets/refactor-report.md), with before/after metrics and test evidence.
- The refactored code, as a series of small changes the user can review step by step.

## Guardrails
- If no tests cover the code, write characterisation tests first or stop and say so. Never refactor uncovered code on trust.
- Preserve behaviour exactly, including error messages, exceptions, ordering and logging that callers or tests may rely on.
- Never edit or delete existing tests to make a refactor pass. A test that must change means behaviour changed.
- Don't change public interfaces, database schemas or serialised formats without the user's explicit agreement.
- Stop and ask when the plan grows beyond what the user approved.

## Works with
- **ey-code-health-scan** (Accelerator Toolkit): if the `ey-code-health-scan` skill is available, run its script as that skill describes and include the results as the before and after metrics. If it isn't, continue with manual measurement from [the hotspot method](references/hotspot-ranking.md) and mention that installing it would add deterministic complexity and duplication metrics.
- **ey-dead-code-finder** (Accelerator Toolkit): if the `ey-dead-code-finder` skill is available, run its script as that skill describes and include the results as dead-code candidates. If it isn't, continue with manual reference searches and mention that installing it would add deterministic dead-code detection.
- **ey-test-case-generation**: for characterisation tests when coverage is missing.
- **ey-code-review**: review the refactor diff before merge.
