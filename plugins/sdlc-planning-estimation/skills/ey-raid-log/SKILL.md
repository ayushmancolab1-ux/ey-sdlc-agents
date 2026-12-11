---
name: ey-raid-log
description: >-
  Creates and maintains a project RAID log of risks, assumptions, issues and dependencies, giving every
  entry an owner, likelihood and impact score, due or review date, status, response and escalation path,
  kept as markdown or CSV under docs/sdlc/. Reviews the log for stale, ownerless or overdue entries and
  drafts escalations and steering summaries. Use when the user asks to start or update a RAID log, record
  a delivery risk, track a dependency on another team or vendor, log an assumption or an open issue, or
  prepare a risk summary for a steering meeting. Not for security threat analysis of a design (use
  ey-threat-modeling), live production incidents (use ey-incident-triage) or story sizing (use
  ey-estimation).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "06-planning-estimation"
  owner: "ey-sdlc-agents"
---

# RAID Log Agent
Keeps one current, owned list of the risks, assumptions, issues and dependencies that could change the delivery plan.

## When to use
- "Start a RAID log for this project", "add this risk to the RAID log".
- "We depend on the payments team's API by March; track it."
- "Which RAID items are overdue or have no owner?"
- "Summarise our top risks for the steering committee."
- Other planning agents found a risk, assumption or dependency that needs tracking.

## When not to use
- Security threats against a system design (spoofing, tampering and so on): use **ey-threat-modeling**.
- A live outage or production alert: use **ey-incident-triage**.
- Ranking backlog items: use **ey-backlog-prioritization**.
- Technical debt items in the codebase: use **ey-tech-debt-assessment**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Open the existing log at `docs/sdlc/planning/raid-log.md` (or `raid-log.csv` if the team uses CSV). Keep its IDs and format; only create a new log if none exists.
- Load the scoring scale, escalation thresholds and columns from [the RAID guide](references/raid-guide.md).

## Workflow
1. **Classify each new entry** using the definitions in [the RAID guide](references/raid-guide.md): a risk may happen, an issue has happened, an assumption is believed true but unconfirmed, a dependency is something the project needs from outside the team. Rewrite risks in cause-event-effect form ("Because …, … may happen, which would …").
2. **De-duplicate.** Check the log for the same item under other wording; update it instead of adding a second entry.
3. **Fill every field**: ID (`R-001`, `A-001`, `I-001`, `D-001`), title, description, owner (a role or named owner the user gives), date raised, due or next review date, status, response and linked stories or milestones.
4. **Score** risks and issues on likelihood and impact (1-5 each). Score = likelihood × impact. Issues have likelihood 5 by definition. Mark scores you inferred.
5. **Choose a response**: avoid, reduce, transfer or accept for risks; an action plan with a date for issues; a validation step and date for assumptions; an agreed date and contact for dependencies.
6. **Apply escalation rules.** Anything at or above the escalation threshold, overdue, or without an owner goes on the escalation list with a drafted message for its escalation path.
7. **Review the whole log** on every update: close resolved items with a closing note, turn risks that happened into issues (keep the link), turn disproven assumptions into risks or issues, and flag entries not reviewed in the last two weeks.
8. **Write the log** and summarise in chat: what was added, changed and closed, the top five by score, and the escalation list.

## Output
- `docs/sdlc/planning/raid-log.md` (or `.csv` using the column header in [the RAID guide](references/raid-guide.md#csv-header)), updated in place with a dated change note at the bottom.
- On request, a steering summary: top risks and issues, dependencies at risk, decisions needed, and trend since the last summary.

## Guardrails
- Don't assign an owner the user hasn't named; mark it `Owner: TBC` and put it on the escalation list.
- Don't delete entries. Close them with a reason so the history stays auditable.
- Don't soften scores to make a report look better; show changes with the reason.
- Keep client names, personal data and commercial figures out of the log unless the user confirms the log is stored where that is allowed.
- Don't create tickets or send messages yourself; draft them for the user unless a connected tool is available and the user asks.

## Works with
- **ey-backlog-prioritization** and **ey-sprint-planning**: read dependencies and risks from the log, and add new ones they find.
- **ey-estimation**: sends the assumptions behind wide ranges.
- **ey-threat-modeling**: accepted security residual risks can be cross-referenced here as delivery risks.
- **ey-release-readiness**: checks open high-score items before go-live.
- **ey-sdlc-orchestrator**: reviews the log at each gate.
