# CycloneDX notes

What `scripts/sbom.py` writes, field by field, and where the data comes from. The script is the source of truth.

## Document

| Field | Value |
|---|---|
| `bomFormat` | `CycloneDX` |
| `specVersion` | `1.5` |
| `serialNumber` | `urn:uuid:<uuid>`: the first 16 bytes of the SHA-256 of the root and component data, as a version-5 UUID. Same components, same serial, whatever the timestamp |
| `version` | `1` |
| `metadata.timestamp` | `--timestamp` (ISO 8601, converted to UTC), else `SOURCE_DATE_EPOCH`, else the current time |
| `metadata.tools.components[]` | `ey-sbom-generate` and its version |
| `metadata.component` | `{"type": "application", "bom-ref": "root-application", "name": <repository folder name>}` |
| `components[]` | One entry per unique ecosystem, name and version, sorted by `bom-ref` |

## Component

| Field | Value |
|---|---|
| `type` | `library` |
| `bom-ref` | The purl for exact versions; `<purl>#<constraint>` or `<purl>#unversioned` otherwise, so every reference is unique |
| `group` | Maven only: the `groupId` (npm scopes stay in `name`, as in the purl) |
| `name` | The package name (Maven: the `artifactId`) |
| `version` | Only when the version is exact |
| `purl` | `pkg:npm`, `pkg:pypi`, `pkg:maven`, `pkg:nuget`, `pkg:golang`. No `@version` for ranges |
| `scope` | `required` for runtime dependencies; `optional` for dev, test, provided, optional and peer dependencies |
| `licenses` | When known: `{"license": {"id"}}` for common SPDX IDs, `{"expression"}` for SPDX expressions (`OR`, `AND`, `WITH`, parentheses), else `{"license": {"name"}}` |
| `properties` | `ey:source` (the manifest or lockfile, POSIX path relative to `--path`) and, for ranges, `ey:version-constraint` |

## Where the data comes from
- Lockfiles win over manifests in the same folder, so versions are exact where a lockfile exists.
- **Licences** are only present in `package-lock.json` (v2/v3). Maven, Gradle, pip, poetry, NuGet and Go files don't carry licences, so those components show as unknown in the summary.
- Maven parent POMs and imported BOMs are not resolved. Dependencies whose version is managed there appear without a version.
- Transitive dependencies are included when a lockfile lists them (`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `poetry.lock`, `Pipfile.lock`, `gradle.lockfile`, `packages.lock.json`, `go.sum`). Manifests list direct dependencies only.
- The dependency graph (`dependencies[]`) is not emitted.

## Reproducibility
- No network access. Components are sorted, keys keep a fixed order, and the serial number depends only on content.
- Byte-identical output needs a fixed timestamp: pass `--timestamp` or set `SOURCE_DATE_EPOCH`.
- The report envelope's `generated_at` also follows `SOURCE_DATE_EPOCH`.

## Output files
- `--format json` (stdout or `--output`): the standard toolkit envelope. `artifacts.cyclonedx` holds the SBOM; `summary` holds the counts.
- `--format md`: the licence summary.
- `--cyclonedx [FILE]`: the raw CycloneDX JSON. Without `FILE` it goes to `<path>/sbom.cdx.json`.
- `--save`: the envelope under `.ey-agents/reports/ey-sbom-generate/` plus `<path>/sbom.cdx.json` (or the `--cyclonedx` file).

## Validating
Validate with the official CycloneDX tooling if it's available, for example `cyclonedx validate --input-file sbom.cdx.json --input-version v1_5`. The script itself does not bundle the schema.
