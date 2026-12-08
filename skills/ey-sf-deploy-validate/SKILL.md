---
name: ey-sf-deploy-validate
description: >-
  Runs a check-only (validation) deployment of Salesforce DX metadata to a sandbox or scratch org with the
  sf CLI, runs the specified Apex tests, and reports component errors, test failures and code coverage in
  a readable summary. It never performs a real deployment. Use when the user asks to validate a Salesforce
  deployment, check-only deploy, test a package.xml against an org, or run QA validation in a sandbox.
  Not for production releases.
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only) and the Salesforce sf CLI, already authorised to the target org. Connects to that org through sf only; no other network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "salesforce"
  owner: "ey-sdlc-agents"
---

# Salesforce Deploy Validator
Proves a Salesforce deployment would succeed, with its Apex tests and coverage, without changing the org.

## When to use
- "Validate this package.xml against the QA sandbox", "check-only deploy force-app to my scratch org".
- "Will this deploy? Run the tests too", "what's our coverage for this deployment?".
- After **ey-sf-metadata-inventory** generated a manifest, or before handing a release to the person who deploys it.

## When not to use
- Real deployments, quick deploys or anything aimed at production: a human performs those. Use **ey-salesforce-deployment** for the runbook.
- Building the package.xml: use **ey-sf-metadata-inventory**.
- Static review of Apex/LWC without an org: use **ey-apex-static-scan**.

## Before you start
<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
<!-- ey:project-context:end -->

## Workflow
1. **Ask the user for the org alias.** Never guess it, never pick one from `sf org list`, and never reuse an alias from another task.
2. Agree what to validate: a manifest (`--manifest manifest/package.xml`) or a source folder (`--source-dir force-app`), and the test level. For `RunSpecifiedTests`, get the test class names from the user or from **ey-sf-metadata-inventory** (`artifacts.apex_tests`).
3. Run the script with `--help` first (see *Scripts*), then run it with `--format json`.
4. If it exits **2** saying the org could not be confirmed as a sandbox or scratch org: stop, tell the user, and ask them to confirm the org is not production. Only if they explicitly confirm, re-run with `--confirm-org-is-not-production`.
5. If it exits **3**, the sf CLI is missing: tell the user to install it and authorise the org (`sf org login web --alias <ALIAS>`).
6. Read `summary.success`, then the findings, using [the output reference](references/validate-output.md):
   - Component errors (EY-SFVAL-001): show file:line and the fix.
   - Test failures (EY-SFVAL-002): show the assertion message and stack trace.
   - Coverage (EY-SFVAL-003/004): list the classes below 75% and suggest **ey-test-case-generation**.
7. On success, report `summary.validation_id` so a human can quick-deploy it later. Don't run that deploy yourself.

## Scripts
Run `python3 scripts/sf_validate.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/sf_validate.py --path <repo> --target-org <ALIAS> --manifest manifest/package.xml --format json
python3 scripts/sf_validate.py --path <repo> --target-org <ALIAS> --source-dir force-app --test-level RunLocalTests --format json
python3 scripts/sf_validate.py --path <repo> --target-org <ALIAS> --manifest manifest/package.xml \
  --test-level RunSpecifiedTests --tests AccountServiceTest,OrderServiceTest --wait 60 --format json
```
- Exit codes: `0` means no findings at or above `--fail-on` (default `none`, so read `summary.success`), `1` means there are some, `2` means a usage error **or an org that could not be confirmed as non-production**, `3` means `sf` is missing.
- JSON: `summary.success`, `summary.status`, `summary.validation_id`, `summary.org` (`alias`, `username`, `org_id`, `instance_url`, `kind`, `confirmed_by_user`), `summary.components_deployed`, `summary.component_errors`, `summary.tests_run`, `summary.test_failures`, `summary.coverage_percent`, `summary.classes_below_75`; `artifacts.coverage` (per class, lowest first) and `artifacts.command`.
- The script runs only `sf org display` and `sf project deploy validate`. Access tokens and session IDs are scrubbed from all output.

## Output
- A chat summary: org alias and kind, SUCCEEDED or FAILED, component errors, test failures and coverage, then the next step for each failure.
- Optional saved reports: `.ey-agents/reports/ey-sf-deploy-validate/<YYYYMMDD-HHMM>.{json,md}` (with `--save`).

## Guardrails
- Get the org alias from the user. Never choose an org yourself.
- **Never add `--confirm-org-is-not-production` on your own initiative.** Pass it only after the user has explicitly confirmed, in this conversation, that the org is not production.
- Never run `sf project deploy start`, `sf project deploy quick` or any other command that changes an org; production deployments are performed by a human.
- Never print, log or copy access tokens, session IDs or auth URLs, even if sf shows them elsewhere.
- Don't change test levels or skip tests to make a validation pass; report the failure instead.

## Works with
- **ey-sf-metadata-inventory** generates the manifest and the Apex test mapping for `--tests`.
- **ey-apex-static-scan** catches code risks before validation.
- **ey-salesforce-deployment** turns a successful validation into a deployment runbook; **ey-test-case-generation** raises coverage.
