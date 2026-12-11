---
name: ey-sprint-planning
description: >-
  Builds a sprint plan from a prioritised, estimated backlog: works out capacity from team availability,
  leave, public holidays and focus factor, drafts a single sprint goal, selects a commitment that fits
  recent velocity, and decides what happens to carry-over from the previous sprint. Use when the user
  asks to plan the next sprint or iteration, calculate team capacity, write a sprint goal, decide what
  fits in the sprint, or re-plan after unfinished work rolls over. Reads backlog markdown or CSV,
  velocity history and the availability the user supplies. Not for ranking the backlog (use
  ey-backlog-prioritization), sizing stories (use ey-estimation) or release go/no-go decisions (use
  ey-release-readiness).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "06-planning-estimation"
  owner: "ey-sdlc-agents"
---

# Sprint Planning Agent
Turns an ordered, sized backlog and the team's real availability into a sprint goal and a commitment the team can keep.

## When to use
- "Plan sprint 14", "what can we fit in the next two weeks?", "draft a sprint goal".
- "Work out our capacity; two people are on leave and there's a holiday."
- "Three stories rolled over; re-plan the sprint."
- The SDLC orchestrator moves from planning into the first or next build iteration.

## When not to use
- The backlog has no agreed order: use **ey-backlog-prioritization** first.
- Items have no sizes: use **ey-estimation** first.
- Deciding whether a release can go live: use **ey-release-readiness**.
- Long-running risks and cross-team dependencies: record them with **ey-raid-log**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Gather: sprint dates and length, team members with their days available, holidays, recurring ceremonies and support duty, the velocity of the last three to six sprints, the ordered backlog with sizes, and the previous sprint's unfinished items.
- If velocity history is missing, say so and use capacity in person-days with a conservative focus factor from [the capacity worksheet](references/capacity-worksheet.md).

## Workflow
1. **Compute capacity** with [the capacity worksheet](references/capacity-worksheet.md): available person-days after leave, holidays and ceremonies, times the focus factor. Show the table.
2. **Set the velocity range.** Take the average and the lowest of recent sprints, scaled by this sprint's capacity relative to a normal sprint. Plan to the lower end, not the average.
3. **Review carry-over first.** For each unfinished item: re-estimate the *remaining* work, ask whether it still serves the goal, and either keep it, return it to the backlog or split it. Never carry over silently or keep the original points as if nothing was done.
4. **Draft one sprint goal**: a single sentence describing the outcome for users or the business, not a list of tickets. Propose two options if the top of the backlog points in different directions.
5. **Select the commitment** from the top of the ordered backlog, in order, until the planned velocity is reached. Respect dependencies; skip an item whose dependency is not done and say why. Leave about 10-20% slack for unplanned work and support, unless the team says otherwise.
6. **Check the plan.** Every committed item has acceptance criteria and a size; no single person holds most of the points; specialist work (for example DBA, security review) is booked; known risks are in the RAID log.
7. **Write the plan** from the [sprint plan template](references/capacity-worksheet.md#sprint-plan-template) and summarise in chat: goal, capacity, committed points against planned velocity, carry-over decisions and stretch items.

## Output
- `docs/sdlc/planning/sprint-<number>-plan.md`: dates, capacity table, velocity basis, sprint goal, committed items, stretch items, carry-over decisions, risks and dependencies.

## Human gate
The team, not the agent, commits. Post the goal, capacity, the committed list and the carry-over decisions, then ask:

*"Sprint <number> commitment: reply **commit** or **request changes: …**"*

Mark the plan *Proposed* until the team confirms; then mark it *Committed* with the date. If the SDLC orchestrator is running, it records the decision in `docs/sdlc/JOURNEY.md`.

## Guardrails
- Don't plan above the lower end of the velocity range to hit a date; show the gap instead.
- Don't assign stories to named individuals unless the team asks.
- Don't change sizes or priority order yourself; send them back to ey-estimation or ey-backlog-prioritization.
- Keep personal reasons for absence out of the plan; record days available only.
- Don't move items in Jira or Azure DevOps unless the user asks and a connected tool is available.

## Works with
- **ey-backlog-prioritization**: supplies the ordered backlog.
- **ey-estimation**: supplies sizes and re-estimates carry-over.
- **ey-raid-log**: records risks and dependencies found while planning.
- **ey-requirements-analyst**: fixes stories that lack acceptance criteria before they are committed.
- **ey-sdlc-orchestrator**: records the commitment in the journey.
