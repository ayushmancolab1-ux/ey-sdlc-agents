---
name: ey-tech-debt-assessment
description: >-
  Assesses technical debt across a repository or system and produces a debt register where each item has
  a type, location, interest (the ongoing cost of living with it), principal (the effort to fix it), risk
  and owner, plus hotspots found by combining git churn with complexity, and a ranked paydown plan sized
  for upcoming sprints. Use when the user asks to assess or quantify tech debt, find hotspots, build a
  debt register or backlog, decide what to refactor first, or justify a modernisation budget. Draws on
  git history, code-health and dead-code toolkit reports, TODO and FIXME markers, outdated dependencies
  and test gaps. Not for line-level review of a change (use ey-code-review) or for doing the refactoring
  (use ey-code-optimization).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "03-review-optimization"
  owner: "ey-sdlc-agents"
---

# Tech Debt Assessment Agent
Finds where technical debt actually costs the team, prices it, and turns it into a ranked plan the product owner can schedule.

## When to use
- "Assess the tech debt in this repo", "where are our hotspots?", "build a tech debt register".
- "What should we refactor first?", "we need a case for a modernisation budget".
- Before a large feature lands in an old area, or at a quarterly planning cycle.
- After an incident or a run of defects that points at one part of the code.

## When not to use
- Reviewing a specific diff or PR: use **ey-code-review**.
- Carrying out a refactoring: use **ey-code-optimization**.
- Vulnerable or outdated packages in depth: use **ey-dependency-analysis**.
- Ordering the whole product backlog: use **ey-backlog-prioritization** (this skill feeds it).
- Slow endpoints or queries: use **ey-performance-optimization**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Check for an existing register (`docs/sdlc/tech-debt/register.md`) and update it rather than starting again.
- Load the [scoring guide](references/scoring-guide.md) and the [register template](references/debt-register-template.md).

## Workflow
1. **Agree the scope and horizon.** Whole repo or named modules; the history window (default 12 months); and what "cost" means to this team (lead time, defects, incidents, onboarding). If the user has a goal (a feature, a migration, a cloud move), weight debt in that path.
2. **Gather evidence, deterministic first.** Run the toolkits listed under *Works with* if they're installed. Then read git history for churn and authorship: `git log --since="12 months ago" --format= --name-only | sort | uniq -c | sort -rn | head -50`, and count bug-fix commits per file (messages matching `fix|bug|hotfix`). Also collect `TODO`/`FIXME`/`HACK` markers, outdated major versions in manifests, disabled or skipped tests, and copy-pasted modules.
3. **Find the hotspots.** Rank files by churn × complexity (cyclomatic or cognitive complexity from the code-health report, or lines of code as a fallback). A complex file nobody touches is cheap debt; a complex file changed every week is expensive. Show the top ten in a table.
4. **Write register items.** Group evidence into items a team could pick up (one module or one decision, not one line). For each, record type, location, evidence, interest, principal, risk and a suggested owner role, using the scales in the [scoring guide](references/scoring-guide.md). State the interest in the team's own terms ("every change to pricing takes about two extra days and causes one defect a month").
5. **Rank and plan.** Score each item with the formula in the scoring guide, then group the top items into a paydown plan: quick wins (low principal, any interest) first, then the high-interest hotspots split into increments that fit a sprint, each with a measurable exit check. Suggest a sustained capacity share (for example 15–20% of each sprint) rather than a single "debt sprint".
6. **Record what you didn't assess** (areas with no history, generated code, vendored code) so nobody mistakes silence for health.
7. **Write the register and plan** from the [template](references/debt-register-template.md), and summarise in chat: the top five items, the hotspot table and the proposed capacity.

## Output
- `docs/sdlc/tech-debt/register.md` (create or update) from the [register template](references/debt-register-template.md).
- `docs/sdlc/tech-debt/<YYYY-MM-DD>-paydown-plan.md` with the ranked plan.
- A chat summary for the product owner, in plain language, with no more than five items.

## Guardrails
- Read-only. Don't refactor, delete or reformat anything as part of the assessment.
- Every item cites evidence (a metric, a file, a commit count, a report). No item rests only on opinion or style preference.
- Don't name or rank individual developers; use git authorship only to count how many people know an area (bus factor).
- Be honest about uncertainty: give principal as a range and mark estimates without evidence as low confidence.
- Keep the register to items worth scheduling; fold trivia into one "minor hygiene" item.

## Works with
- **ey-code-health-scan** and **ey-dead-code-finder** (Accelerator Toolkits): if the skills are available, run their scripts as those skills describe and use the complexity, duplication and unused-code results. If they aren't, use lines of code and manual inspection, and mention that installing them would make the hotspots repeatable.
- **ey-dependency-audit** and **ey-coverage-gap-report** (Accelerator Toolkits): if available, run them for outdated-dependency and untested-code evidence.
- **ey-code-optimization**: carries out the refactoring items.
- **ey-dependency-analysis**: plans the upgrade items.
- **ey-backlog-prioritization** and **ey-estimation**: schedule and size the paydown items.
- **ey-raid-log**: records high-risk debt items as risks.
