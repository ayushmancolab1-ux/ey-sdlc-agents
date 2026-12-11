---
name: ey-code-review
description: >-
  Reviews code changes (a branch diff, pull request or set of files) for functional defects, logic errors,
  inconsistencies, missing tests, security smells and coding-standard violations, and produces a
  severity-rated review report with file and line references and suggested fixes. Use when the user asks
  to review code, a PR, a diff or a branch, do a code review before merge, or prepare the code gate.
  Not for refactoring or applying fixes (use ey-code-optimization or ey-defect-resolution).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "03-review-optimization"
  owner: "ey-sdlc-agents"
---

# Code Review Agent
Finds the defects, inconsistencies and standards violations in a change before it merges, and gives the code gate a clear verdict.

## When to use
- "Review my PR", "review this branch", "code review before merge", "check this diff".
- A set of files needs a quality and correctness review.
- The SDLC orchestrator reaches the **Code gate** and needs review evidence.

## When not to use
- Restructuring code or reducing duplication: use **ey-code-optimization**.
- Fixing a known bug or failing test: use **ey-defect-resolution**.
- Applying formatting or naming conventions only: use **ey-coding-standards**.
- A full security assessment: use **ey-security-testing**. This review flags security *smells* only.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

## Workflow
1. **Find the scope.** The default is `git diff <base>...HEAD`, where `<base>` is the profile's default branch or `main`. If the user named files, a PR or a commit range, use that instead. Say what you're reviewing and how many files and lines it covers. If the diff is very large (over ~1,500 changed lines), propose reviewing it in slices.
2. **Understand the intent.** Read the PR description, linked story (`docs/sdlc/requirements/`) or commit messages. A review without intent can only find style issues. Knowing the acceptance criteria lets you find behaviour that's wrong.
3. **Run deterministic checks if they're available** (see *Works with*), and keep their findings to merge in step 5.
4. **Review against [the checklist](references/review-checklist.md)** in this order: correctness and edge cases → error handling → concurrency and state → security → performance → tests → readability → standards. Read the surrounding code, not just the changed lines: many defects sit where new code meets old.
5. **Classify each finding** using [severity guidance](references/severity-guide.md):
   - **Blocker**: incorrect behaviour, data loss, a security hole, or a broken build or test.
   - **Major**: likely bug, a missing test for new logic, or an error swallowed.
   - **Minor**: maintainability or clarity.
   - **Info**: a suggestion or praise.

   Give each finding a confidence (high/medium/low), `file:line`, what is wrong, why it matters, and a concrete suggested fix (a small code snippet where it helps). Merge duplicates, including those reported by the scanners.
6. **Give the verdict for the code gate:** **Approve**, **Approve with comments** (Minor or Info only), or **Request changes** (any Blocker, or Majors without an agreed plan).
7. **Write the report** from the template, then summarise in chat: the verdict, counts by severity, and the top three findings.

## Output
- `docs/sdlc/reviews/<YYYY-MM-DD>-<branch>.md`, using [assets/review-report.md](assets/review-report.md).
- A short chat summary with the verdict and links to the report sections.

## Guardrails
- This review is read-only. Change code only when the user asks, and then hand off to the right sibling skill.
- Don't report style nits as Major. Over-rating noise makes people ignore the real issues.
- Mark uncertain findings as low confidence rather than leaving them out or stating them as fact.
- Never paste secrets into the report. Reference their location and redact the value.

## Works with
- **ey-code-health-scan**, **ey-secrets-scan** (Accelerator Toolkits): if a skill is available, run its script as that skill describes and include the results. If it isn't, continue with manual review and mention that installing it would add deterministic scanning.
- **ey-coding-standards**: its packs supply the rule IDs to cite for standards findings.
- **ey-sdlc-orchestrator**: consumes the verdict at Gate 3 (Code).
