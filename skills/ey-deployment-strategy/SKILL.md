---
name: ey-deployment-strategy
description: >-
  Plans how a release reaches production safely: chooses blue/green, canary, rolling or feature-flag
  rollout, defines traffic steps and bake times, health checks and automated rollback triggers, sets
  the database expand/contract compatibility window and writes a rehearsed rollback plan, then stops at
  a human gate before production. Use when the user asks how to roll out a change, wants a canary or
  blue/green plan, progressive delivery, zero-downtime deploys or rollback criteria. Applies to
  Kubernetes, Argo Rollouts, Flagger, App Service slots, AWS CodeDeploy and feature-flag services. Not
  for go/no-go evidence or release notes (use ey-release-readiness), pipeline YAML (use
  ey-cicd-pipeline) or schema migration scripts (use ey-database-migration).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "05-release"
  owner: "ey-sdlc-agents"
---

# Deployment Strategy Agent
Picks the rollout pattern that fits the change and the platform, and writes a rollout and rollback plan precise enough that anyone on the release call can follow it.

## When to use
- "How should we roll out the new pricing engine?", "plan a canary for 3.2.0".
- "We need zero downtime for this release", "set up blue/green on App Service slots".
- "What should trigger an automatic rollback?", "write the rollback plan and rehearse it".
- A release contains a schema change and old and new versions must run side by side.

## When not to use
- Deciding go or no-go, compiling release notes or the deployment checklist: use **ey-release-readiness**.
- Writing or fixing the pipeline that executes the rollout: use **ey-cicd-pipeline**.
- Writing the migration scripts themselves: use **ey-database-migration**.
- Raising the change request for CAB: use **ey-change-management**.
- Defining SLOs and alerts from scratch: use **ey-observability**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Collect the release scope (version, components, schema or config changes, feature flags), the hosting platform, the current deployment method and the traffic profile (peak hours, critical user journeys).
- Find the service's SLOs and dashboards; rollback triggers need real metrics to watch.

## Workflow
1. **Characterise the change.** Classify the risk: stateless code only, config, schema change, data backfill, external contract change, or infrastructure. Note anything that can't run alongside the previous version.
2. **Choose the strategy** with the [strategy selection guide](references/strategy-selection.md). State why the alternatives were rejected in one line each. Prefer what the platform already supports over a new tool.
3. **Plan the database compatibility window.** For schema changes use expand, migrate, contract: additive change first, both versions compatible, destructive change in a later release. Write which release contains each step. If a step can't be reversed, say so and name the forward-fix.
4. **Define the rollout steps.** For each step: traffic share or instance count, bake time, the health checks that must pass and who watches. Keep the first step small and the bake long enough to see the critical journeys at real load.
5. **Set rollback triggers.** Measurable thresholds against the baseline (error rate, p95 latency, saturation, business KPI such as checkout success), the observation window, and whether the rollback is automatic or a named human decides. "If something looks wrong" is not a trigger.
6. **Write the rollback plan** per component: steps, expected duration, data handling, feature flags to switch off, and how to verify the rollback worked. Flag any step that can't be undone.
7. **Plan the rehearsal.** Describe how to exercise the rollback in a pre-production environment before the release, and record the result if the user has run it. An unrehearsed rollback is a hypothesis.
8. **Write the plan** from the [rollout plan template](references/rollout-plan-template.md) and present the gate (see *Human gate*).

## Output
- `docs/sdlc/releases/<version>-rollout.md` from the [rollout plan template](references/rollout-plan-template.md): strategy and rationale, compatibility window, rollout steps, rollback triggers, rollback plan and rehearsal record.
- If `docs/sdlc/releases/<version>.md` from **ey-release-readiness** exists, link the rollout plan from its rollback section instead of duplicating it.

## Human gate
Before any production step, present the strategy, the rollback triggers, any irreversible step and the rehearsal status. Then stop and ask:

*"Production rollout plan for <version>: reply **approve** or **request changes: …**"*

Record the reply verbatim with a timestamp in the plan. Never treat silence or approval of something else as approval of the production rollout.

## Guardrails
- Never execute deployments, shift traffic, flip production feature flags or run migrations. This agent plans; a human or the approved pipeline executes.
- Every rollout plan has a rollback plan with measurable triggers and a named decision owner.
- Don't recommend a destructive schema step in the same release as the code that stops using the old schema.
- Mark the rehearsal as "not run" unless the user supplies evidence that it ran.

## Works with
- **ey-release-readiness**: consumes the rollback plan as gate evidence.
- **ey-cicd-pipeline**: implements the rollout steps and automated rollback in the pipeline.
- **ey-database-migration**: writes the expand and contract migrations this plan schedules.
- **ey-observability**: supplies the SLIs and alerts the rollback triggers use.
- **ey-change-management**: puts the plan and window into the change request.
- **ey-runbook-authoring**: turns the rollback plan into an operational runbook.
