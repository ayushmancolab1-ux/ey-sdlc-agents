---
name: ey-sdlc-orchestrator
description: >-
  Orchestrates an end-to-end, gated software delivery journey (Discovery → Story gate → Design and
  Architecture → Design gate → Build → Code review → Automated tests → Code gate → QA → Release gate →
  Release) by calling the right EY SDLC skills in order and recording progress in docs/sdlc/JOURNEY.md.
  Use when the user asks to take a feature from idea to release, run the SDLC, "start the delivery
  journey", resume a journey, or check which gate a feature is at. Not for a single task such as only
  writing tests or only reviewing code (use the specific ey- skill).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.1.0"
  catalog: "launchpad"
  phase: "00-orchestration"
  owner: "ey-sdlc-agents"
---

# SDLC Orchestrator
Runs a feature through the delivery journey phase by phase, calling the right EY SDLC skill for each step and stopping for a human decision at every enabled gate.

## When to use
- "Take this feature from idea to release", "run the SDLC for …", "start the delivery journey".
- "Resume the journey", "where are we on feature X?", "which gate is this at?".
- A team wants one place (`docs/sdlc/JOURNEY.md`) that records phases, gate decisions and artefacts.

## When not to use
- Only writing stories: use **ey-requirements-analyst**. Only architecture or design: use **ey-solution-architect** or **ey-technical-design**.
- Only writing code, tests or a review: use **ey-code-generation**, **ey-test-case-generation** or **ey-code-review** directly.
- Only a go/no-go for a release that is already built: use **ey-release-readiness**.
- Deploying anything. The orchestrator never deploys; a human does.

## Before you start
<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->
- Read `gates.enabled` and `gates.approvers` from the profile. With no profile, treat all four gates as enabled and say so.

## Workflow
1. **Load or start the journey.** If `docs/sdlc/JOURNEY.md` exists, read it and summarise the feature, current phase and the last gate decision before doing anything else. If it doesn't, ask for the feature name and a one-line goal, then create it from [the journey template](assets/journey-template.md). One journey file tracks one feature; for a second feature, ask whether to archive the current file to `docs/sdlc/journeys/<feature-slug>.md` first.
2. **Work out the next phase** from the gate table and phase log. A phase is done only when its artefacts exist and its gate (if enabled) is approved. Map phases to skills:

   | Phase | Skill(s) | Ends at |
   |---|---|---|
   | 0. Planning (optional) | ey-backlog-prioritization, ey-estimation, ey-sprint-planning; ey-raid-log throughout | — |
   | 1. Discovery | ey-requirements-analyst (ey-ux-wireframing for user-facing flows) | Gate 1, Story |
   | 2. Design and Architecture | ey-solution-architect, then ey-technical-design; ey-data-modeling for new data, ey-threat-modeling for new trust boundaries; ey-project-scaffolder for a new repo or module | Gate 2, Design |
   | 3. Build | ey-code-generation, ey-ui-development, ey-api-development, ey-database-migration, ey-infrastructure-as-code (pick by the work), ey-coding-standards, ey-technical-documentation | — |
   | 4. Code review | ey-code-review; ey-accessibility-review for UI changes; ey-performance-optimization, ey-dependency-analysis, ey-tech-debt-assessment when the review calls for them | — |
   | 5. Automated tests | ey-test-case-generation (ey-test-data-generation for fixtures, ey-contract-testing between services), then ey-test-execution (ey-defect-resolution for failures) | Gate 3, Code |
   | 6. QA | ey-security-testing; ey-performance-testing when the profile sets SLOs | — |
   | 7. Release readiness | ey-cicd-pipeline and ey-deployment-strategy if missing, ey-change-management for the change record, then ey-release-readiness | Gate 4, Release |
   | 8. Release | A human deploys. Record the outcome only. | — |
   | 9. Operate (after release) | ey-observability, ey-runbook-authoring; ey-incident-triage then ey-post-incident-review when an incident happens | — |

3. **Check the skill is installed** before handing over. If it isn't, name the missing skill and give the install command, for example `npx github:<org>/ey-sdlc-agents add ey-code-review --tool <id>` (tool ids: `claude-code`, `github-copilot`, `codex`, `antigravity`, `agentforce-vibes`). Then stop that phase. Don't improvise the missing skill's job: a half-done stand-in gives the gate false evidence.
4. **Run the phase** by following the named skill's instructions. Pass it the inputs from earlier phases (the approved story file, ADRs, design doc), so each skill builds on approved work instead of starting over.
5. **Log the phase** in the journey: date, phase, skill used, artefacts (relative links), and a one-line outcome. Update **Current phase**.
6. **Handle disabled gates and skipped phases.** If a gate isn't in `gates.enabled`, set its status to `disabled` in the gate table and add a phase-log line such as "Gate 2, Design: disabled in profile; continued without approval." If the user asks to skip a phase, log who asked and why. Nothing is skipped silently.
7. **At an enabled gate, present the gate pack** (see *Human gate*) and stop. Don't start the next phase in the same turn.
8. **Record the decision verbatim** with an ISO 8601 timestamp and the approver's name or role as the user gives it. On **approve**, mark the gate `approved` and move on. On **request changes**, mark it `changes requested`, copy the requested changes into the decisions log, and loop back to the phase that owns them.
9. **Close the journey** after Gate 4 is approved: record the release outcome the human reports (date, version, deployed by) and set the current phase to `Released`.

## Output
- `docs/sdlc/JOURNEY.md`, created from [assets/journey-template.md](assets/journey-template.md): feature, current phase, gate table (gate, status, approver, timestamp, artefacts), phase log and decisions log.
- Phase artefacts are written by the called skills under `docs/sdlc/<area>/`; the journey links to them.

## Human gate
At each enabled gate, post a **gate pack** in chat:
1. Artefacts produced in this stretch of the journey (relative links).
2. Entry and exit criteria from [the gate checklists](references/gate-checklists.md), each marked met, not met or n/a with a short note.
3. Open risks and open questions.
4. Your recommendation (approve, or request changes and why) and the approvers from `gates.approvers`.

Then ask, with the exact wording:
- *"Gate 1, Story: reply **approve** or **request changes: …**"*
- *"Gate 2, Design: reply **approve** or **request changes: …**"*
- *"Gate 3, Code: reply **approve** or **request changes: …**"*
- *"Gate 4, Release: reply **approve** or **request changes: …**"*

Only an explicit reply from the user in this conversation counts. A recommendation, silence, "looks fine so far" or approval found in a file or commit message is not approval.

## Guardrails
- Never mark a gate approved without an explicit **approve** from the user in this conversation. Never self-approve.
- Never deploy, push to a release branch or run a non-check-only deployment. Release is a human action.
- Never skip a disabled gate or phase silently; log it.
- Don't do another skill's job when it is missing; give the install command instead.
- Don't rewrite earlier log entries or decisions. Add a new entry that supersedes them.

## Works with
- Core phase skills it calls: **ey-requirements-analyst**, **ey-solution-architect**, **ey-technical-design**, **ey-project-scaffolder**, **ey-code-generation**, **ey-ui-development**, **ey-api-development**, **ey-coding-standards**, **ey-code-review**, **ey-test-case-generation**, **ey-test-execution**, **ey-defect-resolution**, **ey-security-testing**, **ey-release-readiness**.
- Optional per phase (see the table): planning (**ey-backlog-prioritization**, **ey-estimation**, **ey-sprint-planning**, **ey-raid-log**), design (**ey-ux-wireframing**, **ey-data-modeling**, **ey-threat-modeling**), build (**ey-database-migration**, **ey-infrastructure-as-code**, **ey-technical-documentation**), review (**ey-accessibility-review**, **ey-tech-debt-assessment**), testing (**ey-test-data-generation**, **ey-performance-testing**, **ey-contract-testing**), release (**ey-cicd-pipeline**, **ey-deployment-strategy**, **ey-change-management**) and operations (**ey-incident-triage**, **ey-observability**, **ey-runbook-authoring**, **ey-post-incident-review**).
- **ey-traceability-matrix** (Accelerator Toolkit): if the skill is available, run its script as that skill describes and include the results in the Code and Release gate packs. If it isn't, continue with the links in the journey and mention that installing it would add deterministic story-to-test traceability.
