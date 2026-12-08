---
name: ey-apex-static-scan
description: >-
  Scans Salesforce Apex, triggers and Lightning Web Components for security and governor-limit risks:
  SOQL or DML inside loops, hardcoded record IDs, missing sharing declarations, SOQL injection, missing
  CRUD/FLS enforcement, test classes without assertions or using SeeAllData, and unsafe LWC DOM usage.
  Uses Salesforce Code Analyzer when available and built-in rules otherwise. Use when the user asks to
  scan Apex, review Salesforce code quality or security, check governor limits, or run PMD on Apex.
  Not for deploying metadata (use ey-sf-deploy-validate).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). Optional: the sf CLI with the code-analyzer plugin (Salesforce Code Analyzer v5); without it the built-in rules run. No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "salesforce"
  owner: "ey-sdlc-agents"
---

# Apex & LWC Static Scan
Finds governor-limit, sharing, injection and unsafe-DOM risks in Apex and LWC deterministically, so reviews start from evidence.

## When to use
- "Scan my Apex", "any SOQL in loops?", "check our triggers for governor limits", "run PMD on the Apex classes".
- Before a Salesforce PR, a validation deploy or the code gate.
- When **ey-code-review**, **ey-security-testing** or **ey-salesforce-deployment** needs deterministic Apex/LWC findings.

## When not to use
- Validating a deployment against an org: use **ey-sf-deploy-validate**.
- Listing what metadata a project contains or building a package.xml: use **ey-sf-metadata-inventory**.
- Hardcoded credentials (including Salesforce session IDs): use **ey-secrets-scan**.
- Fixing CPU or heap problems found in production: use **ey-performance-optimization**.

## Before you start
<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
<!-- ey:project-context:end -->

## Workflow
1. Run the script with `--help` first (see *Scripts*). Don't read the script source unless it fails.
2. Run the scan with `--format json` at the Salesforce DX project root. The default `--engine auto` uses Salesforce Code Analyzer when `sf code-analyzer` works, otherwise the built-in EY-APEX rules. Use `--engine builtin` when the user wants the EY rule IDs, and `--engine code-analyzer` only when they insist on Code Analyzer.
3. Read `summary.engine` and `summary.by_severity` first, then `findings`.
4. Triage with [the rules and triage guide](references/apex-rules.md), in this order:
   - **SOQL/DML in loops** (EY-APEX-001/002) and **SOQL injection** (EY-APEX-005): show the bulkified or bind-variable fix.
   - **Sharing, hardcoded IDs, SeeAllData, missing assertions**: propose the concrete change per file.
   - **CRUD/FLS** (EY-APEX-006, low confidence): ask whether the class is meant to run in system mode before changing it.
   - **LWC innerHTML / eval** (EY-APEX-009/010): propose template binding or `lightning-formatted-rich-text`.
5. For GitHub code scanning, also produce SARIF with `--format sarif --output apex.sarif`.

## Scripts
Run `python3 scripts/apex_scan.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/apex_scan.py --path <repo> --format json
python3 scripts/apex_scan.py --path <repo> --engine builtin --fail-on high --format json
python3 scripts/apex_scan.py --path <repo> --include "force-app/**" --format sarif --output apex.sarif
```
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error (bad path, unreadable Code Analyzer output), `3` means `--engine code-analyzer` was requested but `sf` or the plugin is missing.
- JSON: `summary.engine` (`builtin` or `code-analyzer`), `summary.files_scanned.apex` / `.lwc`, `summary.by_severity`, `summary.by_rule`. `findings[]` uses the standard envelope; built-in rule IDs are `EY-APEX-001`…`010`, Code Analyzer rules are `<engine>:<rule>` (for example `pmd:ApexCRUDViolation`).

## Output
- A chat summary: engine used, counts by severity, then the findings grouped by rule with file:line and the proposed fix.
- Optional saved reports: `.ey-agents/reports/ey-apex-static-scan/<YYYYMMDD-HHMM>.{json,md,sarif}` (with `--save`).

## Guardrails
- Report findings and propose fixes; don't rewrite Apex or LWC files unless the user asks for the fix.
- Treat EY-APEX-006 (CRUD/FLS) as a question, not a defect, until the user confirms the class should enforce user permissions.
- Don't suppress findings by editing code comments or excluding paths without the user's agreement.
- The script is read-only and makes no network calls; Code Analyzer writes its results to a temporary folder.

## Works with
- **ey-code-review** and **ey-security-testing** fold these findings into their reports.
- **ey-sf-metadata-inventory** shows which Apex classes lack tests; **ey-sf-deploy-validate** proves the fixed code deploys and its tests pass.
- **ey-salesforce-deployment** runs this scan before preparing a deployment.
