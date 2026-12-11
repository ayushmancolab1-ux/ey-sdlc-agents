---
name: ey-openapi-diff
description: >-
  Lints OpenAPI 3.x specifications for quality issues (missing operationIds, descriptions, schemas, security
  schemes, inconsistent naming) and compares two spec versions to classify changes as breaking or
  non-breaking (removed paths or methods, new required parameters, type changes, removed response codes or
  fields). Use when the user asks to validate an OpenAPI or Swagger spec, check API breaking changes, compare
  API versions, or review an API contract. Not for generating the API implementation (use ey-api-development).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). Optional: PyYAML, for YAML specs (JSON works without it). No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "architecture-api"
  owner: "ey-sdlc-agents"
---

# OpenAPI Lint & Breaking-Change Diff
Lints an OpenAPI contract for quality gaps and tells you, deterministically, which changes between two versions will break existing clients.

## When to use
- "Validate / lint our OpenAPI (Swagger) spec", "is this API contract any good?".
- "Does v2 of the spec break existing clients?", "compare these two API versions", "what changed in the API?".
- As a CI or release gate on API contracts (`diff --fail-on breaking`).
- When **ey-api-development**, **ey-code-review** or **ey-release-readiness** has to judge an API contract change.

## When not to use
- Writing or generating the API implementation or the spec itself: use **ey-api-development**.
- Mapping the codebase structure: use **ey-repo-map**.
- Security testing of the running API: use **ey-security-testing**.

## Before you start
<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

## Workflow
1. Run the script with `--help` first (see *Scripts*). Don't read the script source unless it fails.
2. Find the spec or specs (`openapi*.json|yaml`, `swagger*`, `api/`, `docs/`). To compare against the previous version when only one file exists, ask the user which version to compare against, or export it with `git show <ref>:<path> > /tmp/old.json`. Don't change the working tree.
3. Decide on the subcommand:
   - **Quality review of one spec:** `lint SPEC --format json`.
   - **Change review between versions:** `diff OLD NEW --format json`. Run `lint NEW` as well when the user wants a full contract review.
4. If the script exits 2 asking for JSON, the spec is YAML and PyYAML is missing. Ask the user to install `pyyaml` or to provide a JSON export. Don't hand-convert a large spec.
5. Read `summary`, then `findings`. Use [the rules and triage guide](references/lint-and-diff-rules.md):
   - **Breaking change** (`change: "breaking"`, high severity): say who is affected, then recommend restoring the old contract **or** a major version bump with a deprecation window.
   - **Lint finding:** fix duplicates (EY-OAS-006) and broken refs (EY-OAS-008) first, because they break code generation.
6. Check the blind spots that the reference lists (renames, `oneOf`/`allOf`, validation keywords, security changes) by reading the spec diff yourself, and mark anything you add as manual review.

## Scripts
Run `python3 scripts/openapi_diff.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/openapi_diff.py lint api/openapi.json --path <repo> --format json
python3 scripts/openapi_diff.py diff api/openapi-v1.json api/openapi-v2.json --path <repo> --format json
python3 scripts/openapi_diff.py diff old.json new.json --path <repo> --fail-on breaking     # CI gate
python3 scripts/openapi_diff.py diff old.json new.json --path <repo> --format sarif --output api.sarif
```
- The common flags go **after** the subcommand. Spec paths resolve against the current directory first, then against `--path`. Run `lint --help` or `diff --help` for the full flag list.
- `--fail-on breaking` is an alias for `--fail-on high`, because every breaking change is high severity.
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error (file not found, invalid JSON or YAML, not an OpenAPI document, or YAML without PyYAML).
- JSON from `lint`: `summary.spec`, `summary.operations`, `summary.paths`, `summary.openapi`, `summary.by_severity`. Rules are EY-OAS-001 to EY-OAS-008.
- JSON from `diff`: `summary.breaking`, `summary.non_breaking`, `summary.old_version` and `summary.new_version`. Each finding adds `change` (`breaking` or `non-breaking`) and `operation` (`GET /orders/{id}`). `artifacts.removed_operations`, `artifacts.added_operations` and `artifacts.unresolved_refs` are lists. Rules are EY-OAS-101 to EY-OAS-122.

## Output
- **Lint:** counts by severity, then a table (rule, operation, fix), with the fixes that unblock code generation first.
- **Diff:** a verdict line (breaking: yes or no, with counts), the breaking changes grouped by operation with who is affected, the non-breaking changes as changelog lines, and a version-bump recommendation (major for breaking, minor otherwise).
- Optional saved reports: `.ey-agents/reports/ey-openapi-diff/<YYYYMMDD-HHMM>.{md,json,sarif}` with `--save`.

## Guardrails
- Never call a change safe only because the script found nothing. The diff ignores composition keywords, renames and validation rules. Say so.
- Don't edit the spec files as part of a review. Propose the changes, and let the user or **ey-api-development** apply them.
- Don't fetch remote `$ref`s or call the live API. The script is offline and only resolves local `#/` references.
- For a breaking change, always give both options: restore compatibility, or version the API with a deprecation window. The user chooses.

## Works with
- **ey-api-development** writes and changes the contract, and this skill checks it.
- **ey-code-review** and **ey-release-readiness** include the diff verdict in their reports, and **ey-release-notes** can list the non-breaking changes.
- **ey-repo-map** locates the specs and the services that implement them.
