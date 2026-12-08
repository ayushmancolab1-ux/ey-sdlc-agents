---
name: ey-salesforce-deployment
description: >-
  Prepares and validates Salesforce DX deployments: builds package.xml manifests, checks metadata
  dependencies, runs check-only validation deploys with the specified Apex tests against a sandbox or
  scratch org, interprets deployment and test errors, and produces a deployment runbook. Use when the
  user works with Salesforce metadata, Apex, LWC, sf CLI deployments, sandboxes, scratch orgs,
  package.xml, or QA in Salesforce. Not for production deployment execution, which a human performs.
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "05-release"
  owner: "ey-sdlc-agents"
---

# Salesforce Deployment Agent
Prepares a Salesforce deployment and proves it with a check-only validation, so a human can deploy it with confidence.

## When to use
- "Build a package.xml for my changes", "validate this against the QA sandbox", "will this deploy?".
- A validation deploy failed and the user wants the component or Apex test errors explained.
- Preparing a deployment runbook (pre- and post-deployment steps, test level, manual configuration) for UAT or production.

## When not to use
- Executing a real deployment, a quick deploy, or anything in production other than a validation-only run the user has explicitly confirmed: a human performs it.
- Scanning Apex and LWC for security or governor-limit risks: the **ey-apex-static-scan** toolkit, or **ey-security-testing** for a full review.
- Fixing governor-limit or CPU problems: use **ey-performance-optimization**.
- Writing Apex test classes: use **ey-test-case-generation**. The release go/no-go: use **ey-release-readiness**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
<!-- ey:project-context:end -->

- Check the sf CLI is installed (`sf --version`). If it isn't, say so and stop before any org step; manifest building can still continue.
- Read `sfdx-project.json` for package directories and `sourceApiVersion`, and `stack.salesforce` in the profile for `api_version` and `default_org_alias`.

## Workflow
1. **Confirm the target org with the user.** Ask for the alias even if the profile has a default, and repeat it back. Run `sf org list` to show the aliases that are authorised. Then confirm the org type without printing credentials (see [the cheatsheet](references/sf-cli-cheatsheet.md), "Identify the org safely"). If it is production, or you can't tell, stop and ask the user to confirm in so many words that they want a **validation-only** run against production. Never assume.
2. **Inventory the changed metadata.** Default scope: `git diff --name-status <base>...HEAD -- force-app/`. Map each file to its metadata type and member (for example `classes/OrderService.cls` → `ApexClass:OrderService`; `lwc/orderList/*` → `LightningComponentBundle:orderList`; `objects/Order__c/fields/Total__c.field-meta.xml` → `CustomField:Order__c.Total__c`). Include `-meta.xml` companions. List deletions separately: they need a destructive-changes manifest and a human decision.
3. **Check dependencies** using [the pitfalls list](references/apex-lwc-deploy-pitfalls.md): fields and objects referenced by Apex, LWC and flows are in the manifest or already in the target; Apex test classes for every changed class and trigger are identified; API versions are consistent; profiles and permission sets won't overwrite unrelated access.
4. **Build the manifest.** Generate it with `sf project generate manifest` (from source paths or `--metadata` members) into `manifest/package.xml`, then review it by hand: remove unintended members and wildcards that would deploy more than the change. For deletions, generate a `destructiveChangesPost.xml` only if the user confirms each component.
5. **Choose the test level.** Default `RunSpecifiedTests` with the test classes that cover each changed Apex class and trigger (each needs at least 75% coverage from those tests). Use `RunLocalTests` when the user asks, when the mapping is uncertain, or when the target is production. Explain the choice.
6. **Run the check-only validation** against the confirmed sandbox or scratch org: `sf project deploy validate --manifest manifest/package.xml --target-org <alias> --test-level RunSpecifiedTests --tests <A> --tests <B> --wait 60 --json`. Record the job ID. If the wait ends first, fetch the result with `sf project deploy report --job-id <id>`. Never run `sf project deploy start` without `--dry-run`, and never run `sf project deploy quick`.
7. **Interpret failures.** Group component errors and Apex test failures by root cause, give each `file:line` where possible, explain it in plain language and propose the fix (see the pitfalls list). Report coverage per class and trigger, and name the ones under 75%. Fix only what the user asks, then re-validate.
8. **Write the runbook** from the template: org and alias (not credentials), manifest, test level and tests, validation job ID and result, pre- and post-deployment manual steps, the deployment commands for the human to run, and the rollback approach. Summarise in chat: validation result, errors by cause, coverage gaps and next steps.

## Output
- `manifest/package.xml` (and `manifest/destructiveChangesPost.xml` only when the user confirmed deletions).
- `docs/sdlc/releases/sf-deploy-<YYYY-MM-DD>-<alias>.md`, using [assets/deployment-runbook.md](assets/deployment-runbook.md).

## Guardrails
- Never run a non-check-only deploy. Allowed: `sf project deploy validate` and `sf project deploy start --dry-run`. Not allowed: `sf project deploy start` without `--dry-run`, `sf project deploy quick`, `sf project deploy resume` of a real deploy, `sf org delete`, or data-changing commands (`sf data` writes, anonymous Apex that performs DML).
- Never target production unless the user explicitly confirms, in this conversation, a validation-only run against it.
- Always confirm the org alias with the user before any command that contacts an org.
- Never print, log or write session IDs, access tokens, auth URLs or passwords. Don't run `sf org display --verbose` or `sf org open --url-only`, and redact token fields from any JSON output before showing it.
- Don't add confirmation flags (such as `ey-sf-deploy-validate`'s `--confirm-org-is-not-production`) on your own initiative.
- Destructive changes need the user's explicit confirmation per component.

## Works with
- **ey-sf-metadata-inventory** (Accelerator Toolkit): if the `ey-sf-metadata-inventory` skill is available, run its script as that skill describes (changed metadata since the base branch, class-to-test mapping, manifest generation) and include the results. If it isn't, continue with `git diff` and `sf project generate manifest` and mention that installing it would add deterministic metadata inventory.
- **ey-sf-deploy-validate** (Accelerator Toolkit): if available, run its script as that skill describes for step 6, passing the alias the user confirmed, and include its summary. If it isn't, continue with the `sf project deploy validate` command above and mention that installing it would add deterministic validation with production safeguards.
- **ey-apex-static-scan** (Accelerator Toolkit): if available, run its script as that skill describes before validating and include High findings in the runbook. If it isn't, continue without and mention that installing it would add deterministic Apex and LWC scanning.
- **ey-release-readiness**: uses the runbook and validation result as release-gate evidence.
