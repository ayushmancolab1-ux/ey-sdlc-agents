---
name: ey-runbook-authoring
description: >-
  Writes operational runbooks for a service or a specific alert: preconditions and access needed,
  diagnostic checks with expected output, safe actions ordered by risk, verification, rollback and
  escalation paths, with one runbook per alert linked from the alert definition. Use when the user
  asks for a runbook, playbook, on-call guide, SOP or alert response steps, or when a paging alert has
  no runbook. Writes markdown under docs/sdlc/runbooks/ that PagerDuty, Opsgenie, Azure Monitor or
  Prometheus alerts can link to. Not for architecture, API or onboarding documentation (use
  ey-technical-documentation), handling a live incident (use ey-incident-triage) or defining the alerts
  themselves (use ey-observability).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "07-operations"
  owner: "ey-sdlc-agents"
---

# Runbook Authoring Agent
Writes runbooks that a tired on-call engineer who has never seen the service can follow at 3 a.m., one per alert, with every step safe to run in order.

## When to use
- "Write a runbook for the CheckoutHighErrorRate alert."
- "Our alerts have no runbook links; create them for the payments service."
- "Turn this incident's mitigation into a playbook", "write the SOP for rotating the TLS certificate".
- "Create the on-call guide for the order service."

## When not to use
- Architecture overviews, API references, READMEs or onboarding guides: use **ey-technical-documentation**.
- Responding to an incident happening now: use **ey-incident-triage** (it will follow existing runbooks).
- Creating or tuning the alerts and SLOs: use **ey-observability**.
- A one-off release rollout and rollback plan: use **ey-deployment-strategy**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Collect the alert definitions (rule files, dashboards, monitor JSON), the service's architecture notes, deployment method, dependencies and any past incident records in `docs/sdlc/incidents/`.
- Find the escalation contacts as roles or rotations (for example "payments on-call"), not personal names or phone numbers.

## Workflow
1. **List the alerts** for the service with their condition, severity and current runbook link. Each paging alert gets its own runbook; a generic "service down" runbook doesn't tell anyone what this alert means.
2. **Explain the alert.** What the condition measures, what users experience when it fires, and the likely causes ranked by how often they happen (use past incidents if available).
3. **Write preconditions:** the access, tools and permissions the responder needs, and links to dashboards and logs. If access has to be requested, say how, because finding that out mid-incident wastes the first 20 minutes.
4. **Write diagnostic checks** as numbered, read-only steps. Each step has the exact command or console path, what normal looks like, what abnormal looks like, and which action section to go to next.
5. **Write actions ordered from safest to riskiest.** Each action states its risk, whether it is reversible, who may approve it, the exact command, how long it takes to take effect and how to verify it worked. Destructive actions carry a warning line and an approval step.
6. **Add rollback and escalation.** How to undo each action, when to escalate (time limits or conditions), to which rotation, and what information to hand over.
7. **Check it** against the [runbook quality checklist](references/runbook-quality-checklist.md). Replace every vague verb ("check the database", "restart if needed") with a concrete step.
8. **Link it.** Add the runbook path or URL to the alert's annotation or description field in the repository, and add the runbook to the service's runbook index.

## Output
- `docs/sdlc/runbooks/<service>/<alert-name>.md` from the [runbook template](references/runbook-template.md), one per alert, plus `docs/sdlc/runbooks/<service>/README.md` indexing them.
- Updated alert definitions with the runbook link, if the alerts live in the repository.

## Guardrails
- Every command must be copy-pasteable with placeholders clearly marked (`<namespace>`); never include real secrets, tokens or credentials, only where to get them.
- Diagnostics come before actions, and read-only steps are labelled as such.
- Every destructive or state-changing action states its risk, its rollback and who must approve it.
- Use roles and rotations for escalation, never personal names, phone numbers or emails.
- Don't document commands you couldn't verify against the repo or the user's input; mark them "to verify".

## Works with
- **ey-observability**: defines the alerts these runbooks answer and adds the runbook links.
- **ey-incident-triage**: follows these runbooks during incidents and reports missing ones.
- **ey-post-incident-review**: its actions often include writing or fixing a runbook.
- **ey-deployment-strategy**: its rollback plan becomes the release rollback runbook.
- **ey-technical-documentation**: owns the service's general documentation that runbooks link to.
