# OSV queries and severity mapping

How `scripts/dep_audit.py` finds packages, what it sends to OSV.dev, and how it rates each advisory. The script is the source of truth.

## Rules

| Rule | Meaning | Severity |
|---|---|---|
| EY-DEP-001 | An exact package version has a known vulnerability in OSV.dev | from the advisory (below) |
| EY-DEP-002 | The manifest uses a version range (`^1.2`, `>=2.0`), so builds are not reproducible and OSV can't be queried exactly | low |
| EY-DEP-003 | The manifest declares no version (e.g. a Maven dependency managed elsewhere, a bare `requirements.txt` line) | low |

## Inventory
- Supported files: `package-lock.json`, `npm-shrinkwrap.json`, `yarn.lock`, `pnpm-lock.yaml`, `package.json`, `requirements*.txt`, `poetry.lock`, `Pipfile.lock`, `pyproject.toml`, `pom.xml`, `build.gradle(.kts)`, `gradle.lockfile`, `*.csproj`, `packages.lock.json`, `go.mod`, `go.sum`.
- A lockfile in the same folder replaces its manifest (it has exact versions), e.g. `package-lock.json` wins over `package.json`.
- Maven `${property}` versions are resolved from `<properties>` and the project version. Parent POMs and BOM imports are not fetched, so managed versions appear as EY-DEP-003.
- Components are deduplicated by ecosystem, name and version. `.gitignore`, `node_modules`, `target`, `build`, `dist` and `.venv` are skipped.

## What is sent to OSV.dev
- Only components with an exact version are queried. The request body is `{"queries": [{"package": {"name", "ecosystem"}, "version"}]}`: package names and versions, never file contents or paths.
- `POST https://api.osv.dev/v1/querybatch` in batches of up to 1000, then `GET https://api.osv.dev/v1/vulns/<id>` once per advisory for the details.
- 30-second timeout. `urllib` honours `HTTPS_PROXY`, `HTTP_PROXY` and `NO_PROXY`.
- Any network or response error stops the run with exit code `2` and a message that suggests `--offline`. Partial results are never reported as complete.
- `--cache-dir DIR` stores each response as `<sha256 of the request>.json` and reuses it for 24 hours. Delete the folder to force a refresh.
- Go versions are sent without the leading `v`.

## Severity
The first source that gives a rating wins:
1. A CVSS v3.x vector (or a numeric score) in `severity[]`, at the advisory or `affected[]` level. The script computes the v3.1 base score.
2. `database_specific.severity` (GitHub advisories: `CRITICAL`, `HIGH`, `MODERATE`, `LOW`).
3. Otherwise `medium` with `confidence: low`. CVSS v2 and v4 vectors are not scored.

| CVSS base score | Severity |
|---|---|
| 9.0 – 10.0 | critical |
| 7.0 – 8.9 | high |
| 4.0 – 6.9 | medium |
| 0.0 – 3.9 | low |

`MODERATE` maps to `medium`.

## Affected and fixed versions
- `affected` lists the ranges from the advisory entry that matches the package, e.g. `>=0, <4.17.21` (fixed) or `>=0, <=2.19.1` (last affected, no fix yet).
- `fixed_versions` lists every published fix across ranges. Pick the one on the installed major line. When the list is empty the recommendation says no fix is published.
- `aliases` keeps only CVE and GHSA identifiers. `url` links to the OSV page.

## Limits
- "Outdated" means an exact version with a published fix. The script doesn't query package registries for the latest release.
- OSV's `next_page_token` (more than 1000 advisories for one package) is not followed.
- Version ranges and unversioned dependencies can't be checked; fix EY-DEP-002/003 first, then re-run.
