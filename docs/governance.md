# Governance

## Ownership and review
- `.github/CODEOWNERS` names the repository owner. When the repository moves to an organisation, assign an owning team per phase folder, per kit and for the shared tooling.
- **Two approvals for scripts.** Changes under `toolkits/**/scripts/` and `shared/python/` execute on developers' machines, so they need two approving reviews. CODEOWNERS cannot express "two approvals for these paths", so enforce it with a branch ruleset on `main`:
  - Require a pull request, 2 approvals, review from Code Owners, and dismissal of stale approvals.
  - Require the `ci` status checks (all matrix jobs and `build, drift, plugins and site`).
  - Block force pushes and deletions.
- Generated folders (`skills/`, `plugins/`, `.claude-plugin/`, `cli/catalog.json`) are reviewed through their sources; CI fails if they are stale.

## Human gates
Agents never approve gates or deploy. The orchestrator records only explicit approvals typed by a person in the conversation; release and deployment are human actions. Salesforce validation is check-only and refuses production orgs unless explicitly confirmed.

## Versioning and releases
- Each skill carries semver in `metadata.version`. Bump it for any behaviour change; the site's per-skill changelog comes from git history of that field.
- The repository release is `catalog.yaml: release` and the tag `vYYYY.MM.N` (e.g. `v2026.12.1`). Pushing the tag runs `release.yml`, which builds and attaches the zips and `registry.json`. Only maintainers tag releases.
- Deprecate a skill by adding `deprecated: "<reason and replacement>"` under `metadata` in its SKILL.md for at least one release before removing it; the CLI warns on update and the site shows it.

## Standards content
Packs bannered `REPLACE WITH EY OFFICIAL` are placeholders. Replacing them with the official EY guidelines is tracked as a release blocker for any client-facing use.

## Data and privacy
No secrets, client names or personal data in the repository; the validator scans for secret patterns. Usage reporting covers signed-in downloads, installs and agent use only, as described in [usage-reporting.md](usage-reporting.md); toolkit scripts stay offline. The site loads no third-party scripts, fonts or trackers.
