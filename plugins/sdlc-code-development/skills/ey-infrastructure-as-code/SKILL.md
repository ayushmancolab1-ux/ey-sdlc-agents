---
name: ey-infrastructure-as-code
description: >-
  Writes and reviews infrastructure as code to platform standards: Terraform and OpenTofu modules, Azure
  Bicep, AWS CloudFormation and CDK, Kubernetes manifests and Helm charts. Applies module reuse, mandatory
  tags, least-privilege IAM and RBAC, encrypted remote state, pinned providers, private networking and a
  reviewed plan before any apply. Use when the user asks to provision a cloud resource, write a Terraform
  module, create a Bicep or CloudFormation template, add a Kubernetes Deployment or Helm chart, fix tfsec,
  Checkov or kube-linter findings, or review a terraform plan. File types: *.tf, *.tfvars, *.bicep,
  template.yaml, Chart.yaml, values.yaml. Not for build and release pipelines (use ey-cicd-pipeline) or
  blue/green and canary rollout plans (use ey-deployment-strategy).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "02-code-development"
  owner: "ey-sdlc-agents"
---

# Infrastructure as Code Agent
Writes cloud and cluster infrastructure as reviewable code that meets the platform's tagging, security and state rules.

## When to use
- "Write Terraform for a Postgres database and an app service", "add a Bicep module for a storage account".
- "Create a Kubernetes Deployment, Service and HPA for this API", "turn these manifests into a Helm chart".
- An architecture or design names infrastructure that doesn't exist in code yet.
- Existing IaC fails policy or scanner checks (tfsec, Checkov, kube-linter, PSRule) and needs fixing.
- A `terraform plan` or what-if output needs a review before someone applies it.

## When not to use
- Build, test and deploy pipeline definitions (GitHub Actions, Azure Pipelines, Jenkins): use **ey-cicd-pipeline**.
- Choosing blue/green, canary or feature-flag rollout and its rollback path: use **ey-deployment-strategy**.
- Choosing which cloud services the system should use: use **ey-solution-architect**.
- Dashboards, alerts and SLOs: use **ey-observability**.
- A full threat model of the platform: use **ey-threat-modeling**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find the IaC root (`infra/`, `terraform/`, `deploy/`, `charts/`, `k8s/`), the tool and version (`required_version`, `bicepconfig.json`, `Chart.yaml`), existing modules, the backend or state configuration, and the environments (`envs/dev`, workspaces, `*.tfvars`).
- Load [platform standards](references/platform-standards.md) and the project's own standards, which win.

## Workflow
1. **Restate what to provision**: resources, environments, the network boundary and who or what needs access. If the design doesn't say which environments or regions, ask.
2. **Reuse before writing.** Look for an existing internal module, then a registry module the platform approves, before writing raw resources. Note which one you chose and why.
3. **Lay out the files** to match the repo: for Terraform, `main.tf`, `variables.tf`, `outputs.tf`, `versions.tf` per module and thin per-environment roots; for Bicep, modules plus a parameters file per environment; for Kubernetes, one resource per file or a chart with `values-<env>.yaml`.
4. **Write the code to the standards** in [platform standards](references/platform-standards.md): naming, mandatory tags or labels, pinned provider and chart versions, typed and validated variables with descriptions, no hardcoded IDs or secrets, encryption at rest and in transit, private endpoints, and least-privilege identities scoped to the resource, not the subscription or account.
5. **Handle secrets and state.** Secrets come from the platform's vault by reference, never from variables files. State is remote, encrypted and locked; never commit `*.tfstate` or plan files.
6. **Validate locally** with the read-only commands that exist here: `terraform fmt -check`, `terraform validate`, `tflint`, `bicep build`, `az deployment what-if` (only if the user is already signed in to a sandbox), `helm lint`, `helm template | kubeconform`, and any scanner the repo configures (`tfsec`, `checkov`, `kube-linter`). If none can run, list them for the user.
7. **Produce or review the plan.** If the user can run `terraform plan`, read its output and call out every destroy, replace (`-/+`), IAM or network change. Replacements of stateful resources (databases, disks, key vaults) are blockers until someone confirms them.
8. **Self-check** against the [review checklist](references/iac-review-checklist.md), then summarise: files, resources, standards applied, scanner results and plan risks.

## Output
- IaC files in the repository's infrastructure folder, following its layout.
- A chat summary listing resources added or changed, tags applied, identities and their scopes, scanner results and plan risks.
- If asked, or if the orchestrator is running, `docs/sdlc/build/<story-id>-infrastructure.md` with the same content.

## Human gate
This skill never runs `apply`, `destroy`, `az deployment create`, `kubectl apply` or `helm install`. When the plan is ready, post its risky lines and ask:

*"Plan reviewed: <n> to add, <n> to change, <n> to destroy. Reply **approve** to hand it to your pipeline, or **change: …**"*

## Guardrails
- Read-only commands only. Never change real infrastructure or remote state, and never run `terraform state` or `import` commands without the user asking.
- No secrets, keys, subscription or account IDs, or tenant IDs in code; use variables, data sources or the vault.
- No wildcard IAM actions or resources, no `Owner`/`AdministratorAccess`/`cluster-admin` for workloads, no `0.0.0.0/0` ingress except on a public load balancer the design calls for.
- Pin every provider, module and chart version.
- Don't weaken a scanner rule to make it pass; if a suppression is justified, add it inline with the reason.

## Works with
- **ey-solution-architect** and **ey-technical-design**: supply the target architecture and environments.
- **ey-cicd-pipeline**: runs plan and apply from the pipeline with approvals.
- **ey-deployment-strategy**: uses these resources for blue/green or canary slots.
- **ey-threat-modeling**: its mitigations become network, identity and encryption settings here.
- **ey-observability**: adds diagnostics settings, metrics and alerts to the resources.
- **ey-secrets-scan** (Accelerator Toolkit): if the skill is available, run its script as that skill describes on the IaC folder and include the results. If it isn't, check by hand and mention that installing it would add deterministic secret detection.
