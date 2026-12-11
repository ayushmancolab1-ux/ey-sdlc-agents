---
name: ey-sbom-generate
description: >-
  Generates a CycloneDX 1.5 JSON software bill of materials (SBOM) from the repository's lockfiles and
  manifests, with package URLs (purl), versions, scopes and licences where available. Use when the user asks
  for an SBOM, CycloneDX, a bill of materials, a licence inventory or supply-chain compliance evidence. Not
  for vulnerability checks (use ey-dependency-audit).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). No network access: works fully offline and is deterministic."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "security-compliance"
  owner: "ey-sdlc-agents"
---

# SBOM Generator
Produces a reproducible CycloneDX 1.5 bill of materials and a licence summary from the repository's lockfiles and manifests.

## When to use
- "Generate an SBOM", "give me a CycloneDX file", "list our third-party components and licences".
- Supply-chain or licence compliance evidence for a release, an audit or a customer request.
- When **ey-release-notes** or a release gate needs a component inventory attached.

## When not to use
- Known vulnerabilities, CVEs or upgrade advice: use **ey-dependency-audit**.
- Hardcoded secrets: use **ey-secrets-scan**.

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
2. Ask where the SBOM should go if the user didn't say. The default is `sbom.cdx.json` at the repository root.
3. Write the SBOM with `--cyclonedx [FILE]`. For a release artefact, pass `--timestamp` (the release time) or set `SOURCE_DATE_EPOCH`, so the file is byte-identical when regenerated.
4. Run `--format md` (the default) for the licence summary and show it to the user. Point out components with no licence data and any `parse_errors`.
5. If licences matter (distribution, copyleft review), say that only `package-lock.json` carries licences; Maven, Gradle, pip and Go components need a registry lookup or a dedicated licence tool. See [CycloneDX notes](references/cyclonedx-notes.md).
6. For vulnerability status of the same components, hand over to **ey-dependency-audit**.

## Scripts
Run `python3 scripts/sbom.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/sbom.py --path <repo>                                   # markdown licence summary
python3 scripts/sbom.py --path <repo> --cyclonedx                       # writes <repo>/sbom.cdx.json
python3 scripts/sbom.py --path <repo> --cyclonedx dist/app.cdx.json --timestamp 2024-01-01T00:00:00Z
python3 scripts/sbom.py --path <repo> --format json                     # envelope, SBOM in artifacts.cyclonedx
```
- **Where the SBOM goes.** `--format json` prints the standard toolkit report envelope (to stdout or `--output`) with the full CycloneDX document in `artifacts.cyclonedx`. The raw CycloneDX file is written only with `--cyclonedx [FILE]` (default `<path>/sbom.cdx.json`) or with `--save`, which also writes `<path>/sbom.cdx.json`. Without those flags nothing is written.
- `--format md` prints the licence summary: counts by licence, then components with no licence data (first 50).
- Exit codes: `0` ok, `2` usage error (bad `--path`, `--timestamp` or profile). There are no findings, so `--fail-on` never triggers exit `1`.
- JSON: `summary.components`, `summary.by_ecosystem`, `summary.by_scope`, `summary.licences`, `summary.unknown_licences`, `summary.serial_number`, `summary.cyclonedx_file`, `summary.parse_errors`; `artifacts.cyclonedx` is the SBOM.

## Output
- The CycloneDX 1.5 JSON file at the path the user chose (default `sbom.cdx.json`).
- A chat summary: component counts by ecosystem and scope, the licence table, and the unknowns.
- Optional saved reports: `.ey-agents/reports/ey-sbom-generate/<YYYYMMDD-HHMM>.{json,md}`.

## Guardrails
- Don't invent licences, versions or suppliers. Leave unknowns empty and list them.
- Don't claim the SBOM is complete when `parse_errors` is non-empty, or when dependencies come from places the parsers can't see (parent POMs, vendored code, container images).
- Write the SBOM only where the user agreed. The script never changes source files.
- An SBOM is an inventory, not a security verdict. Don't describe components as safe.

## Works with
- **ey-dependency-audit** checks the same components against OSV.dev.
- **ey-release-notes** can attach the SBOM to release evidence; **ey-secrets-scan** completes the pre-release security pass.
