---
name: ey-dependency-audit
description: >-
  Inventories third-party dependencies from lockfiles and manifests (npm, yarn, pnpm, pip/poetry, Maven,
  Gradle, NuGet, Go) and checks them against the OSV.dev vulnerability database, reporting CVE/GHSA IDs,
  severity, affected and fixed versions, and outdated or unpinned packages. Use when the user asks for a
  dependency audit, vulnerable libraries, CVEs in dependencies, upgrade recommendations, or software
  composition analysis. Not for generating an SBOM document (use ey-sbom-generate).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). NETWORK: the only toolkit script that uses the network; it sends package names and versions (never source) to https://api.osv.dev, honouring HTTPS_PROXY. Use --offline for an inventory with no network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "security-compliance"
  owner: "ey-sdlc-agents"
---

# Dependency Vulnerability Audit
Lists every third-party package the repository declares and flags the versions with known vulnerabilities, with the version that fixes each one.

## When to use
- "Audit our dependencies", "which libraries have CVEs?", "is lodash 4.17.20 vulnerable?", "what should we upgrade?".
- Software composition analysis before a release, a code gate or a security review.
- When **ey-security-testing** or **ey-code-review** needs deterministic dependency findings.

## When not to use
- A CycloneDX SBOM or licence inventory: use **ey-sbom-generate**.
- Hardcoded secrets in source: use **ey-secrets-scan**.
- A broad OWASP review of the application code: use **ey-security-testing**.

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
2. **Network check.** This is the only toolkit script that uses the network. It sends package names and versions to OSV.dev, never source code. If the user or the project forbids outbound calls, or you are unsure, run with `--offline` (inventory and pinning checks only) and say that vulnerability data was not fetched.
3. Run with `--format json`. Add `--cache-dir .ey-agents/cache/osv` when you will re-run within a day, and `--save` to keep the report under `.ey-agents/reports/ey-dependency-audit/`.
4. Read `summary` first (`components`, `pinned`, `vulnerable_components`, `by_severity`, `parse_errors`), then `findings`.
5. Triage with [OSV and severity notes](references/osv-and-severity.md):
   - **EY-DEP-001 (vulnerable version):** group by package. Recommend the lowest `fixed_versions` entry on the same major line where possible, and say when the upgrade is a major-version jump. For transitive packages (`direct: false`), name the direct dependency to upgrade or the override mechanism (npm `overrides`, Maven `dependencyManagement`, Gradle constraints).
   - **EY-DEP-002 / EY-DEP-003 (range or no version):** recommend committing a lockfile or pinning. These packages could not be checked against OSV.
6. If the exit code is `2` with "could not reach OSV.dev", tell the user, check `HTTPS_PROXY`, and offer `--offline`.
7. For GitHub code scanning, also produce SARIF with `--format sarif --output deps.sarif`.

## Scripts
Run `python3 scripts/dep_audit.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/dep_audit.py --path <repo> --format json
python3 scripts/dep_audit.py --path <repo> --offline --format json          # no network
python3 scripts/dep_audit.py --path <repo> --cache-dir .ey-agents/cache/osv --fail-on high --format json
python3 scripts/dep_audit.py --path <repo> --format sarif --output deps.sarif
```
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error **or a network error** (the message suggests `--offline`).
- JSON: `summary.components`, `summary.pinned`, `summary.vulnerable_components`, `summary.advisories`, `summary.by_severity`, `summary.offline`, `summary.parse_errors`.
- `findings[]` uses the standard envelope plus `package`, `ecosystem`, `installed_version`; vulnerability findings also carry `advisory`, `aliases` (CVE/GHSA), `cvss_score`, `affected`, `fixed_versions`, `scope`, `direct` and `url`. `file` is the manifest or lockfile that declares the package.
- `artifacts.inventory[]` lists every component (`ecosystem`, `name`, `version`, `scope`, `direct`, `pinned`, `purl`, `license`, `source`).

## Output
- A chat summary: components and ecosystems, vulnerable packages by severity, then an upgrade table (package, installed, fixed, advisories) and the pinning issues.
- Optional saved reports: `.ey-agents/reports/ey-dependency-audit/<YYYYMMDD-HHMM>.{json,md,sarif}`.

## Guardrails
- State whether the run was online or `--offline`. Never claim "no vulnerabilities" from an offline run.
- Don't upgrade dependencies or edit lockfiles yourself unless the user asks. Present the plan first.
- Don't send anything but package names and versions to external services, and don't add other vulnerability sources without the user's approval.
- Treat `confidence: low` severities (no CVSS v3 or database rating) as unrated and say so.

## Works with
- **ey-sbom-generate** builds the CycloneDX inventory from the same parsers.
- **ey-secrets-scan** covers leaked credentials; **ey-security-testing** and **ey-code-review** fold these findings into their reports.
