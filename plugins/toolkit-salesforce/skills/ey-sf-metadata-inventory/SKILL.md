---
name: ey-sf-metadata-inventory
description: >-
  Inventories a Salesforce DX project (sfdx-project.json and source-format metadata): counts by metadata
  type, Apex class-to-test and trigger mapping, LWC component dependencies, custom objects and fields,
  API-version consistency, and generates package.xml manifests for selected or changed components. Use
  when the user asks what is in a Salesforce project, needs a package.xml, wants changed metadata since a
  branch, or checks Apex test mapping. Not for running deployments.
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). Optional: git, for --changed-since. Pure file parsing: no sf CLI, no org access, no network."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "salesforce"
  owner: "ey-sdlc-agents"
---

# Salesforce Metadata Inventory
Tells you exactly what a Salesforce DX project contains and builds the package.xml for it, from the files alone.

## When to use
- "What's in this Salesforce project?", "how many Apex classes and flows do we have?".
- "Build a package.xml", "give me a manifest of everything changed since main".
- "Which Apex classes have no tests?", "which handler does this trigger call?", "what does this LWC depend on?".
- Checking that component `apiVersion`s match `sourceApiVersion` before a release.

## When not to use
- Validating or deploying metadata against an org: use **ey-sf-deploy-validate** (check-only) or **ey-salesforce-deployment** (the runbook).
- Security or governor-limit risks in Apex and LWC: use **ey-apex-static-scan**.
- Non-Salesforce repository structure: use **ey-repo-map**.

## Before you start
<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
<!-- ey:project-context:end -->

## Workflow
1. Run the script with `--help` first (see *Scripts*). Don't read the script source unless it fails.
2. Run it with `--format json` at the folder that holds `sfdx-project.json`.
3. Read `summary` (counts by type, Apex classes, test classes, classes without tests), then the `artifacts` the user asked about: `components`, `apex_tests`, `triggers`, `lwc`, `objects`.
4. For a manifest:
   - All components: add `--generate-manifest manifest/package.xml`.
   - Changed components: add `--changed-since <branch or tag> --generate-manifest manifest/changed.xml`. Ask which ref to compare with if the user didn't say.
   - Use `--api-version` only when the user names a version; otherwise `sourceApiVersion` is used.
5. Explain the findings using [the metadata types and rules reference](references/metadata-types.md):
   - API-version drift (EY-SFINV-001/002): list the components and suggest aligning them.
   - Classes without tests (EY-SFINV-003) and triggers without handlers (EY-SFINV-005): suggest **ey-test-case-generation** or a handler refactor.
   - Missing LWC dependencies (EY-SFINV-004): check whether they come from a package dependency before calling them broken.
6. If `artifacts.changed.deleted` is not empty, tell the user those deletions need a separate, human-reviewed `destructiveChanges.xml`.

## Scripts
Run `python3 scripts/sf_inventory.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/sf_inventory.py --path <repo> --format json
python3 scripts/sf_inventory.py --path <repo> --generate-manifest manifest/package.xml --api-version 62.0
python3 scripts/sf_inventory.py --path <repo> --changed-since main --generate-manifest manifest/changed.xml --format json
```
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error (no `sfdx-project.json`, unknown git ref, bad `--api-version`), `3` means git is missing (only with `--changed-since`).
- JSON: `summary.by_type`, `summary.apex_classes`, `summary.test_classes`, `summary.classes_without_tests`, `summary.changed_components`; `artifacts.components` (type → members), `artifacts.apex_tests` (class → tests), `artifacts.triggers` (object, events, handlers), `artifacts.lwc` (`depends_on`, `missing`), `artifacts.objects`, `artifacts.changed` (`files`, `deleted`, `components`), `artifacts.manifest` (`path`, `version`, `members`).
- `--generate-manifest` writes only the file you name. Formats: `md` and `json`.

## Output
- A chat summary: counts by metadata type, the Apex test mapping gaps, and the findings table.
- The package.xml path and its member count when a manifest was generated.
- Optional saved reports: `.ey-agents/reports/ey-sf-metadata-inventory/<YYYYMMDD-HHMM>.{json,md}` (with `--save`).

## Guardrails
- Don't run `sf` commands or deploy anything from this skill; hand the manifest to **ey-sf-deploy-validate** or the user.
- Never write a `destructiveChanges.xml` on your own; deletions need a human decision.
- Don't overwrite an existing package.xml without asking; suggest a new file name instead.
- The script is read-only on source and makes no network calls.

## Works with
- **ey-sf-deploy-validate** validates the generated manifest against a sandbox or scratch org.
- **ey-salesforce-deployment** uses the inventory and manifest in its deployment runbook.
- **ey-apex-static-scan** scans the code; **ey-test-case-generation** writes tests for classes without them.
