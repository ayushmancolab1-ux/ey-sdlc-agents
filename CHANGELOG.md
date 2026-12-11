# Changelog

All notable changes to this repository. Releases are tagged `vYYYY.MM.N`; each skill also carries its own semver in `metadata.version` (per-skill history is on its catalogue page).

## [2026.12.1] - unreleased

### Added (2026-12-11)
- 22 new Launchpad agents and two new domains, so every SDLC domain has its own agents: Planning & Estimation (backlog prioritization, estimation, sprint planning, RAID log), Discovery & Design (UX wireframing, data modeling, threat modeling), Code Development (database migration, infrastructure as code, technical documentation), Review & Optimization (accessibility review, tech-debt assessment), Testing & Security (test data, performance testing, contract testing), Release (CI/CD pipeline, deployment strategy, change management), Operations & Maintenance (incident triage, observability, runbook authoring, post-incident review). Catalogue: 40 agents in 8 domains plus 12 toolkit skills. The SDLC Orchestrator (1.1.0) routes to all of them.
- Sign-in (demo accounts), laptop linking (`ey-agents login`, device code), usage reporting and the Agent Review Cockpit with IT, Project Manager and Project Lead dashboards. See docs/usage-reporting.md.
- Every agent's "Before you start" asks once for the org project and reports its use when the laptop is linked.

### Changed (2026-12-11)
- Downloads and `add`/`update` need sign-in. "No telemetry" is replaced by the usage-reporting policy.
- The home page shows all eight domains again.

### Changed
- Removed the Salesforce Deployment Agent and the Salesforce toolkit kit (Apex & LWC Static Scan, Metadata Inventory, Deploy Validator) and the Salesforce Delivery Pack bundle, at the product owner's request. Catalogue: 18 agents, 12 toolkit skills in 5 kits.
- Home page groups agents into a Delivery Journey section and phases 02 to 04.
### Added
- SDLC Agent Launchpad: 18 instruction skills across phases 00–05 (orchestration with four human gates, discovery and design, code development, review and optimization, testing and security, release).
- Agent Accelerator Toolkits: 12 script skills in 5 kits (code quality, security and compliance, test intelligence, architecture and API, delivery governance), Python 3.10+ standard library, JSON/Markdown/SARIF output.
- Standards packs (industry defaults, marked `REPLACE WITH EY OFFICIAL`): general, Java/Spring, .NET, JavaScript/TypeScript, Python, Salesforce Apex/LWC, security/OWASP.
- Build pipeline: sync, flatten, strict validation, registry, deterministic zips per skill, bundle and tool, Claude plugin marketplace, drift check.
- `ey-agents` CLI (Node 18+, no dependencies): init, list, add, remove, update, doctor, bundle, with tool-folder dedupe and a sha256 lock file.
- Catalogue site (`catalogue_frontend/`): agent cards with a circle per coding agent, per-agent install pages (zip download, CLI command, instructions to paste into the coding agent), toolkit pages and an install guide.
- CI on Linux, macOS and Windows; release and GitHub Pages workflows.
