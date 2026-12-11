---
name: ey-backlog-prioritization
description: >-
  Orders and splits a product backlog using WSJF (cost of delay divided by job size) or MoSCoW, with a
  written rationale for every rank and a sequence that respects dependencies. Splits oversized epics and
  stories with standard splitting patterns (workflow steps, business rules, data variations, happy path
  first). Use when the user asks to prioritise or rank the backlog, score items with WSJF, apply MoSCoW,
  decide what comes next, re-order after priorities change, or split a story that is too big. Works on
  markdown backlogs in docs/sdlc/requirements/, CSV exports and Jira or Azure DevOps lists. Not for
  sizing items (use ey-estimation), choosing what fits in a sprint (use ey-sprint-planning) or writing
  stories from a brief (use ey-requirements-analyst).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "06-planning-estimation"
  owner: "ey-sdlc-agents"
---

# Backlog Prioritization Agent
Puts the backlog in a defensible order, with the reason for every position written down, and splits items that are too big to rank honestly.

## When to use
- "Prioritise this backlog", "rank these features with WSJF", "MoSCoW these stories for the MVP".
- "What should we build next?" or "re-order the backlog now that the deadline moved".
- "This story is too big, split it" before it is ranked or sized.
- The SDLC orchestrator needs an ordered backlog before estimation and sprint planning.

## When not to use
- Writing epics and stories from a brief, BRD or notes: use **ey-requirements-analyst**.
- Story points, t-shirt sizes or forecast ranges: use **ey-estimation**.
- Deciding what the team commits to this sprint: use **ey-sprint-planning**.
- Tracking delivery risks and cross-team dependencies over time: use **ey-raid-log**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find the backlog: `docs/sdlc/requirements/`, a CSV export, or a list the user pasted. If items have no IDs, number them `ITEM-001`, `ITEM-002` so the order can be referenced.
- Ask which method to use if the user hasn't said: **WSJF** for flow and cost-of-delay decisions, **MoSCoW** for a fixed-date or MVP scope cut. Both are described in [the WSJF and MoSCoW guide](references/wsjf-moscow-guide.md).
- Collect the business drivers: deadlines, regulatory dates, OKRs, committed customer dates. Without them, ranks are guesses.

## Workflow
1. **Check the items are rankable.** Each needs a title, an outcome and a rough size. Items larger than the team can finish in one sprint, or that mix several outcomes, go to step 2 first.
2. **Split oversized items** with [the splitting patterns](references/story-splitting-patterns.md). Each slice must deliver something a user or stakeholder can see, not a technical layer. Keep the parent ID and suffix the slices (`STORY-12a`, `STORY-12b`).
3. **Score.** For WSJF, score user/business value, time criticality, risk reduction/opportunity enablement and job size on the relative Fibonacci scale, then compute `WSJF = (value + time criticality + risk reduction) / job size`. For MoSCoW, assign Must, Should, Could or Won't-this-time against the stated deadline and keep Musts at or under about 60% of capacity. Mark every score that you inferred rather than read from an input.
4. **Write the rationale.** One sentence per item that names the driver behind its rank ("regulatory date 31 March", "unblocks three other stories"). A rank without a reason is not finished.
5. **Apply dependencies.** Build the dependency list from the items, the technical design and the RAID log. Move an item below anything it depends on, even if its score is higher, and say so. Flag cycles and external dependencies with no date.
6. **Find ties and conflicts.** Where scores tie or a stakeholder's stated priority contradicts the scores, list both options for the product owner rather than picking silently.
7. **Write the ordered backlog** from the template in [the WSJF and MoSCoW guide](references/wsjf-moscow-guide.md) and summarise in chat: top ten, items split, dependency moves and open decisions.

## Output
- `docs/sdlc/planning/backlog-priority-<yyyy-mm-dd>.md`: method, scoring table, ordered list with rationale, splits, dependency moves and open decisions.
- On request, the same order as CSV (`rank,id,title,score,rationale`) next to it, for import into the tracker.

## Human gate
The product owner owns the order. Post the top of the ranked list, the splits and the open decisions, then ask:

*"Backlog order: reply **approve** or **request changes: …**"*

Never present the order as agreed until the product owner approves it.

## Guardrails
- Don't invent business value, deadlines or customer commitments. Ask, or mark the score as an assumption.
- Don't change story wording or acceptance criteria while splitting beyond what the split needs; send rewrites to ey-requirements-analyst.
- Show the arithmetic for WSJF so anyone can check it.
- Don't reorder items in Jira or Azure DevOps unless the user asks and a connected tool is available.

## Works with
- **ey-requirements-analyst**: supplies the stories and writes acceptance criteria for new slices.
- **ey-estimation**: sizes the ordered items; its sizes can refine WSJF job size.
- **ey-sprint-planning**: takes the approved order into sprint commitment.
- **ey-raid-log**: source of dependencies and risks that move items.
- **ey-sdlc-orchestrator**: calls this skill during planning.
