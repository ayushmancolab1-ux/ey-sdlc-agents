---
name: ey-cicd-pipeline
description: >-
  Builds and hardens CI/CD pipelines: build, test, scan and deploy stages, dependency caching, quality
  and security gates, actions and images pinned to a digest or SHA, OIDC federation instead of
  long-lived cloud secrets, and protected environments with required approvals. Use when the user asks
  to create, fix, speed up or secure a pipeline, add a test or scan stage, or review a workflow file.
  Covers GitHub Actions (.github/workflows/*.yml), Azure DevOps (azure-pipelines.yml), GitLab CI
  (.gitlab-ci.yml) and Jenkinsfile. Not for cloud infrastructure code (use ey-infrastructure-as-code),
  canary or blue/green rollout plans (use ey-deployment-strategy) or go/no-go evidence (use
  ey-release-readiness).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "05-release"
  owner: "ey-sdlc-agents"
---

# CI/CD Pipeline Agent
Creates or hardens the pipeline that builds, tests, scans and deploys the repository, so every change takes the same gated path to production.

## When to use
- "Set up CI for this repo", "add a pipeline that builds, tests and deploys to dev".
- "Our pipeline takes 25 minutes, speed it up", "cache the npm/Maven dependencies".
- "Add a secrets scan and dependency audit stage", "fail the build under 80% coverage".
- "Replace the stored cloud keys with OIDC", "require an approval before production".
- Reviewing an existing workflow file for security or reliability problems.

## When not to use
- Terraform, Bicep, CloudFormation or Kubernetes manifests for the platform itself: use **ey-infrastructure-as-code**.
- Choosing canary, blue/green or rolling releases, traffic steps and rollback triggers: use **ey-deployment-strategy**.
- Deciding whether a specific release may go: use **ey-release-readiness**.
- Running the tests and interpreting failures: use **ey-test-execution**.
- New repository skeleton including a first pipeline: use **ey-project-scaffolder**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find the CI platform from existing files (`.github/workflows/`, `azure-pipelines.yml`, `.gitlab-ci.yml`, `Jenkinsfile`). If there are none, ask which platform the team uses; don't pick one.
- Read the build and test commands from the profile or the build files, and the environments (dev, test, prod) and cloud the project deploys to.

## Workflow
1. **Inventory what exists.** List each pipeline, its triggers, stages, runners, secrets referenced and environments. Note what each stage costs in time if run logs are available.
2. **Agree the target flow.** Propose the stages as a short list: checkout, restore with cache, build, unit test with coverage, static analysis and scans, package once, deploy to dev, integration tests, promote the same artefact through test and prod. Build once and promote the artefact; rebuilding per environment means production runs something nobody tested.
3. **Write or edit the pipeline** using the [platform patterns](references/platform-patterns.md) for the CI system in use. Keep the repo's existing job names where possible, so branch protection rules and status checks keep working.
4. **Add the gates.** Tests and coverage threshold from the profile, the scans the project uses (secrets, dependencies, SAST, licence), and fail on the agreed severity. A gate that only warns is a report, not a gate; say which gates block.
5. **Harden it.** Apply the [hardening checklist](references/pipeline-hardening-checklist.md): least-privilege token permissions, pinned third-party actions and images, OIDC federation to the cloud, no secrets in logs or on pull requests from forks, protected environments with required reviewers, concurrency limits and timeouts.
6. **Make it fast.** Cache dependencies keyed on the lockfile, run independent jobs in parallel, skip work with path filters only where it is safe, and fail fast on cheap checks first.
7. **Validate.** Run the platform's linter if available (`actionlint`, `az pipelines` validation, `gitlab-ci-lint`, Jenkins declarative linter). If you can't run it here, say so. Never trigger a real deploy to check your work.
8. **Summarise** the changes, the gates and whether each blocks, the secrets or federated identities the user must create, and the branch protection settings to turn on.

## Output
- Pipeline files in the repository at the platform's standard path.
- A change summary in chat: stages before and after, gates with block or warn, hardening items applied, and manual set-up steps (identity federation, environment reviewers, branch protection). Save it to `docs/sdlc/releases/pipeline-changes.md` if the user asks.

## Guardrails
- Never paste or commit secret values. Reference the platform's secret store or federated identity by name.
- Don't weaken an existing gate (lower a threshold, add `continue-on-error`, skip a scan) without the user's explicit agreement and a recorded reason.
- Don't run, re-run or approve deployment jobs, and don't change branch protection or environment settings yourself; list them for a human.
- Pin every third-party action or image you add; never introduce `@main`, `@master` or `:latest`.
- Production deploys need a protected environment with a human approver.

## Works with
- **ey-infrastructure-as-code**: owns the cloud resources and identities the pipeline deploys to.
- **ey-deployment-strategy**: defines the rollout the deploy stage carries out.
- **ey-test-execution**: owns test commands and failure analysis inside the pipeline.
- **ey-release-readiness**: uses pipeline results as gate evidence.
- **ey-secrets-scan**, **ey-dependency-audit**, **ey-sbom-generate** (Accelerator Toolkits): if these skills are available, call their scripts from scan stages as each skill describes, using `--format sarif` and `--fail-on`. If they aren't, use the platform's native scanners and mention that installing them would add consistent, offline scan gates.
