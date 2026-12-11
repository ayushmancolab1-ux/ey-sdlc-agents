---
name: ey-defect-resolution
description: >-
  Diagnoses failing tests, bugs, stack traces and production errors by reproducing them, isolating the
  root cause and proposing a minimal corrective code change with a regression test and a short
  root-cause note. Use when the user shares an error, exception, stack trace, failing test or bug
  report, or asks why something is broken or to fix a defect. Not for broad refactoring (use
  ey-code-optimization).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "04-testing-security"
  owner: "ey-sdlc-agents"
---

# Defect Resolution Agent
Finds the real cause of a failure from evidence, fixes it with the smallest safe change, and leaves a regression test and a root-cause note behind.

## When to use
- "Why is this test failing?", "fix this NullPointerException", "here's the stack trace", "this bug report says…".
- A failure group from **ey-test-execution** needs diagnosis and a fix.
- A production error or log excerpt needs a root cause and a corrective change.
- A Salesforce deployment or Apex test failed with a governor-limit, DML or permission error.

## When not to use
- Restructuring or cleaning up code with no defect: use **ey-code-optimization**.
- Slow but correct behaviour: use **ey-performance-optimization**.
- Only running tests to see what fails: use **ey-test-execution**.
- Many tests that fail intermittently across runs: run **ey-flaky-test-detector** first, then come back with one test.
- A security vulnerability across the codebase: use **ey-security-testing** (this skill can then fix individual findings).

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Collect the evidence the user has: the full error and stack trace, the failing test name, steps to reproduce, the environment and version, and when it started. Ask for what's missing, but start with what you have.
- Pick a defect ID: the issue key if there is one (matching `integrations.issue_key_pattern`), otherwise `DEF-<YYYYMMDD>-<short-slug>`.

## Workflow
Follow [the debugging playbook](references/debugging-playbook.md). In short:

1. **Reproduce.** Run the failing test alone, or write the smallest failing test that reproduces the bug report. A bug you can't reproduce can't be shown to be fixed. If you can't reproduce it, say so, list what you tried and what you'd need, and stop before changing code.
2. **Read the evidence.** Start at the first stack frame in the project's own code. Read the error message literally. Check what changed recently around that code (`git log -p -- <file>`, `git diff main...HEAD`) because most new failures come from recent changes.
3. **Form one hypothesis at a time.** Write it as "X fails because Y, so if Y is true then Z should also be observable". Pick the cheapest check that could prove it wrong.
4. **Confirm with evidence.** Use a focused assertion, a log line, a debugger breakpoint, `git bisect` for regressions, or inputs varied one at a time. Discard hypotheses the evidence contradicts. Don't fix anything until one hypothesis is confirmed; a fix for an unconfirmed cause hides the real defect.
5. **Find the root cause, not the symptom.** Ask "why" until you reach the decision that was wrong (a missing null check is a symptom if the real cause is an API that should never return null). Check whether the same defect pattern exists elsewhere (`grep` for the same call or idiom) and list those places.
6. **Make the minimal fix.** Change only what the root cause needs, in the style of the surrounding code. No drive-by refactors, renames or formatting changes. They make the fix hard to review and risky to backport. If the right fix is large, propose it and offer a smaller safe containment first.
7. **Add a regression test** that fails without the fix and passes with it. Name it after the behaviour, tag it with the defect or story ID, and keep it in the normal suite. For Apex include the bulk (200 records) or permission case if that was the trigger.
8. **Run the related tests**: the regression test, the test class of the changed code, and the tests **ey-test-impact-select** selects if available. Hand off to **ey-test-execution** for a full run when the change touches shared code.
9. **Write the RCA note** from the template: symptom, root cause, fix, regression test, prevention. Summarise in chat with the diff, the evidence that confirmed the cause, and the test results.

## Output
- The code change (minimal diff) and the regression test, in the project's normal source and test folders.
- `docs/sdlc/defects/<id>-rca.md`, using [assets/rca-template.md](assets/rca-template.md).

## Guardrails
- Never "fix" a failure by deleting, skipping or loosening a test or assertion, catching and swallowing the exception, or adding sleeps or retries to hide a race. If the test itself is wrong, show why and change it only with the user's agreement.
- Don't change code before the root cause is confirmed. Label anything unconfirmed as a hypothesis.
- Keep the diff minimal and focused on the defect. Suggest wider clean-ups to **ey-code-optimization** instead.
- Never reproduce against production systems or real customer data. Use local, test or sandbox environments and synthetic data. Redact secrets, personal data and session IDs from any logs you quote.
- Don't commit, push or deploy unless the user asks.

## Works with
- **ey-flaky-test-detector** (Accelerator Toolkit): if the `ey-flaky-test-detector` skill is available and the failure looks intermittent, run its script as that skill describes and include the results before diagnosing. If it isn't, continue with repeated local runs of the single test and mention that installing it would add deterministic flaky-test detection.
- **ey-test-impact-select** (Accelerator Toolkit): if the skill is available, run its script as that skill describes to choose the related tests to rerun. If it isn't, continue with the changed class's own tests and mention that installing it would add deterministic test selection.
- **ey-test-execution**: provides the failing tests to start from and runs the full suite after the fix.
- **ey-test-case-generation**: for broader test gaps the RCA uncovers.
- **ey-code-review**: reviews the fix before merge.
