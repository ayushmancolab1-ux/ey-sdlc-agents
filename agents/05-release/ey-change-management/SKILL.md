---
name: ey-change-management
description: >-
  Prepares an ITIL-style change request for a production change: classifies it as standard, normal or
  emergency, assesses impact and risk, checks the change calendar and freeze windows, assembles the
  CAB pack, drafts stakeholder communications and records post-implementation review notes. Use when
  the user needs a change ticket, RFC, CAB submission, change risk score, implementation window,
  maintenance notice or change closure notes. Produces markdown that can be pasted into ServiceNow,
  Jira Service Management or a change log. Not for release notes or changelogs (use ey-release-notes),
  the go/no-go readiness gate (use ey-release-readiness) or rollout mechanics (use
  ey-deployment-strategy).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "05-release"
  owner: "ey-sdlc-agents"
---

# Change Management Agent
Turns a planned production change into a complete change request that a Change Advisory Board can approve, with the communications and closure notes around it.

## When to use
- "Raise a change request for Saturday's 3.2.0 release", "prepare the CAB pack".
- "Is this a standard or normal change?", "score the risk for this change".
- "We need an emergency change to patch the TLS library tonight."
- "Draft the maintenance notice for users", "write the closure notes for CHG-1234".

## When not to use
- Release notes or a changelog from git history: use the **ey-release-notes** toolkit.
- Deciding whether the release is ready (tests, scans, approvals): use **ey-release-readiness**.
- Choosing canary or blue/green and writing rollout steps: use **ey-deployment-strategy**.
- A live outage that needs triage: use **ey-incident-triage**.
- Tracking project risks and issues over time: use **ey-raid-log**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Load the [change policy](references/change-policy.md). If the project has its own change policy or a change calendar in `.ey-agents/standards/`, it wins.
- Gather what is changing, where, when, who implements it, and links to the release document, rollout plan and test evidence if they exist.

## Workflow
1. **Describe the change** in plain words: what, why, which services and environments, and the business reason. One paragraph a CAB member outside the team can follow.
2. **Classify it** as standard (pre-approved, low risk, repeatable, matches a catalogued model), normal, or emergency, using the policy's criteria. Emergency needs a stated reason why it can't wait for the next CAB; a missed deadline alone is not one.
3. **Assess impact.** Affected services, users and regions, downtime or degradation expected, dependent systems and teams, data and compliance implications.
4. **Score the risk** with the policy's matrix (likelihood x impact) and list the main risks with their mitigations. Lower the score only for controls that exist, such as a rehearsed rollback or a canary.
5. **Check the schedule.** Compare the proposed window with the change calendar, freeze periods and other changes on the same services. Flag conflicts and propose an alternative window rather than ignoring them.
6. **Assemble the implementation, test and backout sections.** Link the rollout and rollback plan from **ey-deployment-strategy** and the readiness evidence from **ey-release-readiness**; don't rewrite them. If they don't exist, list them as missing.
7. **Draft communications** from the [templates](references/change-request-template.md): advance notice, start, completion or backout, each with audience, channel and send time.
8. **Present the CAB pack** (see *Human gate*). After implementation, when the user reports the outcome, fill in the post-implementation review notes: result, deviations, incidents caused, and whether the change can become a standard change.

## Output
- `docs/sdlc/changes/<change-id-or-version>.md` from the [change request template](references/change-request-template.md): classification, description, impact, risk score, schedule check, implementation/test/backout references, communications and PIR notes.
- Text blocks ready to paste into the team's change tool. This agent doesn't create the ticket.

## Human gate
Present the classification, risk score, schedule conflicts and missing evidence. Then stop and ask:

*"Change request <id or version>: reply **ready for CAB** or **request changes: …**"*

Record the reply verbatim with a timestamp. CAB approval itself happens in the team's change tool; record the outcome only when the user supplies it.

## Guardrails
- Never submit, approve or close a change in an external system, and never record CAB approval the user hasn't supplied.
- Never classify a change as standard unless it matches a pre-approved change model in the policy.
- Don't schedule into a freeze window without an explicit exception from the user, recorded with the approver's role.
- No personal data, credentials or customer names in communications; use roles and service names.

## Works with
- **ey-release-readiness**: supplies the readiness verdict and test evidence for the CAB pack.
- **ey-deployment-strategy**: supplies the implementation and backout plan.
- **ey-release-notes** (Accelerator Toolkit): if the `ey-release-notes` skill is available, run its script as that skill describes and attach the change list. If it isn't, continue with `git log --oneline <range>` and mention that installing it would add a deterministic change list.
- **ey-raid-log**: receives risks that outlive the change.
- **ey-post-incident-review**: if the change caused an incident, its review feeds the PIR notes.
