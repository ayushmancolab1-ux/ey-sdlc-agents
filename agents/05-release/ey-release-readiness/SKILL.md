---
name: ey-release-readiness
description: >-
  Assesses whether a release is ready by checking gate approvals, test results, coverage, open
  security findings, migrations and configuration, then compiles release notes, a deployment
  checklist and a rollback plan for the release gate. Use when the user asks if a release is ready,
  wants a go/no-go, release notes, a deployment checklist or rollback plan, or is preparing the release
  gate. Not for performing the deployment.
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "05-release"
  owner: "ey-sdlc-agents"
---

# Release Readiness Agent
Gathers the evidence for a release, gives a go/no-go recommendation, and prepares the notes, deployment checklist and rollback plan for the release gate.

## When to use
- "Are we ready to release 2.4.0?", "go/no-go for Friday", "prepare the release gate".
- Compiling release notes, a deployment checklist or a rollback plan for a version.
- The SDLC orchestrator reaches **Gate 4, Release** and needs a gate pack.

## When not to use
- Deploying, promoting or tagging the release: a human does that.
- Only a changelog from git history: the **ey-release-notes** toolkit.
- Running the test suites: use **ey-test-execution**. A security assessment: use **ey-security-testing**.
- Driving the whole journey across phases: use **ey-sdlc-orchestrator**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Ask for, or infer from tags, the release version and the range it covers (`<previous tag>..HEAD`), the target environment and the planned window.

## Workflow
1. **Fix the scope.** Record the version, the git range (`git describe --tags --abbrev=0` for the previous tag), the release branch or commit, the target environment and the planned date. Everything else is checked against this range, so get it right first.
2. **Collect the evidence** listed in [the readiness checklist](references/readiness-checklist.md), from the repository and `docs/sdlc/`:
   - Gate approvals in `docs/sdlc/JOURNEY.md` (Story, Design, Code).
   - Latest test run (`docs/sdlc/test-runs/`) and CI status for the release commit.
   - Coverage against `testing.coverage_threshold` from the profile.
   - Open security findings (`docs/sdlc/security/`), secrets and dependency audit results.
   - Code reviews (`docs/sdlc/reviews/`) and unresolved Blocker or Major findings.
   - Database migrations, configuration and feature-flag changes, infrastructure changes and, for Salesforce, the latest validation deploy and runbook.
   - Traceability: every story in scope has tests and the tests passed.
3. **Mark each checklist item** as **Pass**, **Fail**, **Waived** (only with a named approver and reason the user supplies) or **Unknown** (no evidence found). Cite the evidence file or command for each. Treat missing evidence as Unknown, never as Pass.
4. **Decide the recommended verdict:**
   - **Go:** every blocking item passes.
   - **Go with conditions:** only non-blocking items fail or are unknown, each with an owner and due date.
   - **No-go:** any blocking item fails or is unknown.
5. **Compile release notes** for the range: features, fixes, breaking changes, migrations, known issues, linked story IDs. Write them for the audience (users, operations) rather than copying commit subjects.
6. **Write the deployment checklist:** pre-deployment (backups, change ticket, freeze, communications), ordered deployment steps, smoke tests and post-deployment monitoring, each with an owner role. Take the step details from the project's pipeline and runbooks; don't invent infrastructure.
7. **Write the rollback plan:** triggers (the measurable conditions that start a rollback), the decision owner, steps per component, how data and migrations are reversed (or the forward-fix plan if a migration can't be reversed), and the verification after rollback. A rollback plan that says only "redeploy previous version" is incomplete when the release has schema or data changes.
8. **Write the release document** from the template and present the gate pack (see *Human gate*).

## Output
- `docs/sdlc/releases/<version>.md`, using [assets/release-template.md](assets/release-template.md): readiness verdict, checklist with evidence, release notes, deployment checklist and rollback plan.
- If `docs/sdlc/JOURNEY.md` exists, add a link to the release document in the Release gate row (status stays pending until a human approves).

## Human gate
This agent ends at **Gate 4, Release**. Present the gate pack: the recommended verdict, the failed, waived and unknown checklist items, open risks, and links to the release document sections. Then stop and ask:

*"Gate 4, Release: reply **approve** or **request changes: …**"*

Record the reply verbatim with a timestamp in the release document's gate section (and in `docs/sdlc/JOURNEY.md` if present). On **request changes**, list what to fix and which skill handles each item. Never self-approve, and never treat silence or a general "looks good" about something else as approval.

## Guardrails
- Never perform the deployment, run release pipelines, push tags or merge release branches. This agent prepares; a human deploys.
- Never mark a gate approved or an item waived without an explicit message from the user in this conversation.
- Never turn a missing result into a Pass. Unknown blocks a Go.
- Don't paste secrets, connection strings or customer data into the release document; reference where they are managed.

## Works with
- **ey-release-notes** (Accelerator Toolkit): if the `ey-release-notes` skill is available, run its script as that skill describes for the release range and include the results as the base of the notes. If it isn't, continue with `git log --oneline <previous tag>..HEAD` and mention that installing it would add deterministic changelog generation.
- **ey-traceability-matrix** (Accelerator Toolkit): if available, run its script as that skill describes and include the stories-without-tests count as checklist evidence. If it isn't, continue with a manual check of story IDs against test tags and mention that installing it would add a deterministic traceability matrix.
- **ey-sdlc-orchestrator**: calls this agent at Gate 4 (Release) and records the decision in the journey.
- **ey-test-execution**, **ey-security-testing**: produce the evidence this agent checks; hand back to them for missing or failed items.
