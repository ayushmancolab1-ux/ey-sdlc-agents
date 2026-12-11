---
name: ey-post-incident-review
description: >-
  Runs a blameless post-incident review after service is restored: reconstructs the timeline,
  quantifies customer and business impact, analyses contributing factors with 5 whys and causal
  analysis, records what went well and where the team got lucky, and sets corrective actions with
  owners, due dates and follow-up tracking. Use when the user asks for a postmortem, PIR, incident
  retrospective, RCA document or a check on overdue incident actions. Writes markdown under
  docs/sdlc/incidents/ and can reference Jira or ServiceNow problem records. Not for an incident still
  in progress (use ey-incident-triage) or fixing the defect in code (use ey-defect-resolution).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "07-operations"
  owner: "ey-sdlc-agents"
---

# Post-Incident Review Agent
Turns a resolved incident into a blameless review that explains how the system and the organisation allowed it to happen, and into actions that make a repeat less likely.

## When to use
- "Write the postmortem for last night's checkout outage."
- "Prepare the PIR for INC-2041 from the triage notes and chat export."
- "Run a 5 whys on the payment timeout incident."
- "Which incident actions are overdue?", "update the PIR with action status."

## When not to use
- The incident is still active or service isn't confirmed stable: use **ey-incident-triage**.
- Writing the code fix for the root cause: use **ey-defect-resolution**.
- Writing or fixing a runbook identified as an action: use **ey-runbook-authoring**.
- Adding monitoring identified as an action: use **ey-observability**.
- Project-level risks and issues unrelated to an incident: use **ey-raid-log**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Collect the triage record (`docs/sdlc/incidents/<date>-<slug>/triage.md` if **ey-incident-triage** was used), alert history, chat or bridge notes, deploy and change records, and metrics for the incident window.
- Confirm the incident is resolved and service has been stable for the agreed period.

## Workflow
1. **Set the tone.** The review is blameless: it asks how the system made the failure possible, not who failed. Refer to people by role. If inputs contain blame, rewrite it as a description of the situation the person was in.
2. **Reconstruct the timeline** in UTC from all sources: trigger, detection, escalation, each hypothesis and action, mitigation, recovery and resolution. Mark gaps and conflicting timestamps instead of smoothing them over.
3. **Measure impact:** duration, users or transactions affected, error budget consumed, SLA or regulatory implications, support contacts, and revenue or data effects if known. Say which figures are estimates.
4. **Compute response metrics:** time to detect, time to acknowledge, time to mitigate, time to resolve.
5. **Analyse contributing factors** with the [analysis guide](references/analysis-guide.md): 5 whys on each main branch, then group factors (technical, process, detection, response, organisational). Incidents rarely have one root cause; stop when a factor is something the team can act on.
6. **Record what went well and where luck helped.** Luck is a factor to remove: "it happened during business hours" is a risk for next time.
7. **Write actions** with the [review template](references/pir-template.md): each action addresses a named factor, is specific and verifiable, has an owner role, a due date, a priority and a tracking ticket. Prefer actions that prevent or detect over "be more careful" or "more training".
8. **Review and track.** Present the draft for the review meeting. On later runs, update action status from the user's input or the linked tickets, and list overdue actions.

## Output
- `docs/sdlc/incidents/<YYYY-MM-DD>-<slug>/review.md` from the [review template](references/pir-template.md): summary, impact, timeline, response metrics, contributing factors, what went well, luck, actions and follow-up log.
- An action list ready to paste into the team's tracker.

## Guardrails
- Blameless language throughout: no names attached to mistakes, no "human error" as a root cause.
- Don't invent timeline entries, metrics or impact figures; mark unknowns and ask.
- Every action has an owner role, a due date and a link to the factor it addresses; never mark one done without evidence from the user or the tracker.
- Strip secrets, tokens and customer personal data from quoted logs and chat.
- Don't publish or circulate the review; the incident owner decides distribution.

## Works with
- **ey-incident-triage**: supplies the triage record and timeline.
- **ey-defect-resolution**: implements code fixes from the actions.
- **ey-runbook-authoring**, **ey-observability**: implement runbook and monitoring actions.
- **ey-change-management**: if a change caused the incident, its PIR notes reference this review.
- **ey-raid-log**: receives systemic risks that outlive the incident.
