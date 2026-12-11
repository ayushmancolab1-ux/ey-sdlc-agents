---
name: ey-estimation
description: >-
  Sizes user stories, features and epics with Fibonacci story points, t-shirt sizes or three-point PERT
  ranges, stating the assumptions, unknowns and confidence level behind every number. Compares each item
  with reference stories the team already delivered (reference-class estimation) and turns items too
  uncertain to size into time-boxed spikes. Use when the user asks to estimate, size, point or t-shirt a
  backlog, give a range or forecast for a feature or epic, run a planning-poker style pass, or sanity-check
  existing estimates. Reads stories from docs/sdlc/requirements/, CSV exports and issue-tracker lists.
  Not for ranking the backlog (use ey-backlog-prioritization) or deciding sprint commitment (use
  ey-sprint-planning).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "06-planning-estimation"
  owner: "ey-sdlc-agents"
---

# Estimation Agent
Gives each story or feature a size the team can defend: a number or range, the assumptions behind it, and how confident it is.

## When to use
- "Estimate these stories", "point the backlog", "t-shirt size these epics".
- "How long will this feature take?" or "give me a best, likely and worst case".
- "Do these estimates look right?" before planning or a client commitment.
- The SDLC orchestrator needs sizes before sprint planning.

## When not to use
- Deciding the order of the backlog: use **ey-backlog-prioritization**.
- Choosing what the team commits to in a sprint, or computing capacity: use **ey-sprint-planning**.
- Stories that are vague or lack acceptance criteria: refine them first with **ey-requirements-analyst**.
- Delivery risks that threaten the plan: record them with **ey-raid-log**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find the items: `docs/sdlc/requirements/`, the ordered backlog in `docs/sdlc/planning/`, a CSV export or a pasted list.
- Ask for **reference stories**: two or three items the team finished, with their actual size. Without them, say the estimates are uncalibrated.
- Agree the unit with the user: story points for sprint-level work, t-shirt for epics and roadmaps, PERT ranges for date or budget forecasts. See [estimation methods](references/estimation-methods.md).

## Workflow
1. **Read each item fully**: acceptance criteria, NFRs, design notes, linked dependencies. Look at the code it touches if the repository is available; an unfamiliar module or missing tests is real effort.
2. **List the work drivers** per item: complexity, amount of work, unknowns, integration points, data migration, test effort and review or compliance steps. Effort is not just coding.
3. **Compare with a reference.** Place the item against the reference stories: smaller, about the same, or bigger. Size by comparison, not by summing hours.
4. **Assign the size** on the agreed scale. For PERT, give optimistic, most likely and pessimistic values and compute the expected value and spread with the formulas in [estimation methods](references/estimation-methods.md).
5. **State confidence** as High, Medium or Low, with the reason. Low confidence on a large item means it needs a split or a spike, not a bigger number.
6. **Flag what can't be sized.** If the unknowns dominate, propose a time-boxed spike with the question it must answer, and leave the item unsized.
7. **Check the set.** Look for items sized very differently from similar ones, sizes above the team's split threshold (often 13 points or an L), and totals that contradict known velocity. Run the [estimation checklist](references/estimation-methods.md#estimation-checklist).
8. **Write the estimate table** and summarise in chat: total range, items flagged for split or spike, and the assumptions that move the total most.

## Output
- `docs/sdlc/planning/estimates-<scope>-<yyyy-mm-dd>.md`: method, reference stories, a table of ID, size or range, confidence, key assumptions and drivers, plus spikes and split suggestions.
- For PERT: the aggregate expected value and an 85% range for the whole scope.

## Guardrails
- Estimates are the team's. Present them as a proposal for the team to challenge, not a commitment.
- Never convert story points to hours or days per person; points measure relative size.
- Don't hide uncertainty inside a single number; give a range or a confidence level.
- Don't pad silently. Put contingency in a named line with its reason.
- Don't invent velocity or historical actuals; ask for them or mark the gap.

## Works with
- **ey-backlog-prioritization**: orders the items; sizes here feed its WSJF job size.
- **ey-sprint-planning**: uses these sizes and the team's velocity to fit a commitment.
- **ey-requirements-analyst**: refines items too vague to size.
- **ey-raid-log**: receives the assumptions and risks that drive the widest ranges.
- **ey-repo-map** (Accelerator Toolkit): if the skill is available, run its script as that skill describes to see the modules an item touches. If it isn't, read the repository layout directly and mention that installing it would add a deterministic module map.
