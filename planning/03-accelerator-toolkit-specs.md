# 03 · Agent Accelerator Toolkits: Specifications (6 kits, 15 skills)

Each skill lives at `toolkits/<kit>/<name>/` (e.g. `toolkits/security-compliance/ey-secrets-scan/`).

An **Accelerator Toolkit skill** is a normal Agent Skill whose `scripts/` folder holds a Python entry point. The SKILL.md tells the coding agent when to run the script, how to call it, how to read its JSON output and what to do next. The script does the deterministic work; the agent does the judgement.

## A. Rules for every toolkit script

| Rule | Detail |
|---|---|
| Runtime | Python **3.10+**, **standard library only** by default. If a third-party package adds real value, it is **optional**: the script detects it, uses it when present, and falls back to a stdlib path. Declare it in a PEP 723 inline-metadata header so `uv run` works, and list it in the SKILL.md `compatibility` field. |
| Entry point | One file per skill (`scripts/<snake_name>.py`) using `argparse`. It imports only the vendored `_ey_common.py` / `_ey_parsers.py` from the same folder (`sys.path` set from `__file__`). |
| Common flags | `--path PATH` (target repo, default `.`), `--format md\|json\|sarif` (default `md`), `--output FILE` (default: stdout; with `--save`, writes to `.ey-agents/reports/<skill>/<timestamp>.<ext>`), `--fail-on none\|low\|medium\|high\|critical` (default `none`), `--profile FILE` (default `.ey-agents/profile.yaml` if present), `--include/--exclude GLOB` (repeatable), `--quiet`, `--version`. |
| Ignore rules | Skips `.git`, `node_modules`, `vendor`, `dist`, `build`, `target`, `.venv`, `__pycache__`, `.sfdx`, `.sf` and generated or minified files. Respects `.gitignore` (via `git ls-files` when git exists, else a simple parser). |
| Output envelope (JSON) | `{ "tool": "<skill>", "version": "x.y.z", "generated_at": ISO8601, "target": path, "summary": {...}, "findings": [ { "id", "rule", "severity", "message", "file", "line", "end_line", "recommendation", "confidence" } ], "artifacts": {...} }`. The schema lives in `shared/python/report.schema.json` and tests validate against it. |
| SARIF | Security and quality scanners also emit SARIF 2.1.0, so results can go to GitHub code scanning. |
| Exit codes | `0` finished with no findings at or above `--fail-on`; `1` finished with findings at or above `--fail-on`; `2` usage or config error; `3` an environment dependency is missing (e.g. `sf` or `git` not found), with a clear message. |
| Safety | Read-only on source. Writes only to `--output` or the reports folder. No network unless documented (only `ey-dependency-audit`, with `--offline`). Never prints a full secret. Subprocess calls are limited to `git`, `sf` and named optional scanners, with `shell=False` and timeouts. |
| UX for agents | `--help` text is complete and shows examples, so the SKILL.md can say "run `--help` first; don't read the source". Markdown output starts with a 3–5 line summary followed by a findings table capped at 50 rows; the full list is in JSON. |
| Portability | `pathlib` everywhere. Tested on Linux, macOS and Windows. Output paths are POSIX-style relative to `--path`. |
| Tests | `tests/skills/<skill>/` with fixtures and golden JSON. Every rule has a positive and a negative fixture. Coverage ≥ 85% for each script. |

## B. Kits overview (site tiles)

| Kit id | Tile title | Skills | Count |
|---|---|---|---|
| `code-quality` | Code Quality | ey-code-health-scan, ey-dead-code-finder | 2 |
| `security-compliance` | Security & Compliance | ey-secrets-scan, ey-dependency-audit, ey-sbom-generate | 3 |
| `test-intelligence` | Test Intelligence | ey-coverage-gap-report, ey-test-impact-select, ey-flaky-test-detector | 3 |
| `architecture-api` | Architecture & API | ey-repo-map, ey-openapi-diff | 2 |
| `salesforce` | Salesforce | ey-apex-static-scan, ey-sf-metadata-inventory, ey-sf-deploy-validate | 3 |
| `delivery-governance` | Delivery & Governance | ey-release-notes, ey-traceability-matrix | 2 |

---

## C. Skill specifications

### Kit: Code Quality

#### C1. `ey-code-health-scan`, Code Health Scanner
- **Description:** Runs a deterministic code-health scan that measures file size, function length, cyclomatic complexity and duplicated code blocks across Python, Java, JavaScript/TypeScript, C#, Go and Apex, then ranks maintainability hotspots. Use when the user asks for code metrics, complexity, duplication, technical-debt hotspots, maintainability scoring, or a baseline before refactoring. Not for security issues (use ey-secrets-scan or ey-security-testing).
- **Script:** `scripts/code_health.py`
  - Python: real cyclomatic complexity via `ast`. Other languages: a token-based decision-point count (if, for, while, case, catch, &&, ||, ?:) inside brace-delimited function bodies. Uses `lizard` when installed for higher accuracy.
  - Duplication: normalise lines (strip whitespace and comments, mask literals), rolling hash over windows of `--min-dup-lines` (default 6), report clone groups.
  - Thresholds: from the profile or `references/thresholds.md` defaults (function CC > 10 warn, > 20 high; function > 60 lines; file > 500 lines).
  - Extra flag: `--top N` for the hotspot count.
  - Summary: files, functions, avg/max CC, duplication %, hotspot list (score = CC × length × churn if `git` is available).

#### C2. `ey-dead-code-finder`, Dead Code Finder
- **Description:** Finds candidate dead code (unused functions, classes, exports, files and imports) in Python and JavaScript/TypeScript projects and reports each candidate with a confidence level for human confirmation. Use when the user asks to find unused code, dead code, unused exports or orphan files, or to clean up before refactoring. Not for deleting code automatically.
- **Script:** `scripts/dead_code.py`. Python uses an `ast` definitions-vs-references index across the project. JS/TS uses a regex import/export graph that handles ESM and CJS and respects `package.json` `main`/`exports` and framework entry conventions (Next/Angular routes are marked "low confidence"). Confidence is high, medium or low, with the reason.
- **SKILL.md guardrail:** Present the candidates. Delete only what the user confirms, then run the tests.

### Kit: Security & Compliance

#### C3. `ey-secrets-scan`, Secrets Scanner
- **Description:** Scans the repository (and optionally recent git history) for hardcoded secrets such as cloud keys, tokens, private keys, connection strings, passwords and Salesforce session IDs, using pattern rules plus entropy checks, with redacted output and SARIF for code scanning. Use when the user asks to check for secrets, leaked credentials, API keys or passwords in code, or runs a pre-commit or pre-release security check. Not for dependency vulnerabilities (use ey-dependency-audit).
- **Script:** `scripts/secrets_scan.py`
  - Rules in `references/rules.md` mirror the in-script rule table: AWS access key and secret, Azure storage key and connection string, GCP service-account JSON, GitHub/GitLab tokens, Slack tokens, Stripe keys, JWTs, PEM private keys, generic `password|secret|token\s*[:=]` with an entropy threshold, JDBC/ODBC URLs with credentials, Salesforce `00D…!` session IDs.
  - `--history N` scans the last N commits via `git log -p`. The allowlist comes from `.ey-agents/secrets-allowlist.yaml` (path globs, rule IDs, fingerprints).
  - Output keeps only the first 4 characters of each value plus a SHA-256 fingerprint for allowlisting.
- **SKILL.md next steps:** For true positives, tell the user to rotate the credential first. Removing it from code is not enough when it is in git history.

#### C4. `ey-dependency-audit`, Dependency Vulnerability Audit
- **Description:** Inventories third-party dependencies from lockfiles and manifests (npm, yarn, pnpm, pip/poetry, Maven, Gradle, NuGet, Go) and checks them against the OSV.dev vulnerability database, reporting CVE/GHSA IDs, severity, affected and fixed versions, and outdated or unpinned packages. Use when the user asks for a dependency audit, vulnerable libraries, CVEs in dependencies, upgrade recommendations, or software composition analysis. Not for generating an SBOM document (use ey-sbom-generate).
- **Script:** `scripts/dep_audit.py`. Uses `_ey_parsers.py` (shared with C5). OSV batch query `https://api.osv.dev/v1/querybatch` through `urllib`, honouring `HTTPS_PROXY`. `--offline` gives an inventory only. `--cache-dir` caches responses for 24 hours.
- **Network:** This is the only toolkit script that uses the network. It is stated in the SKILL.md and `compatibility`.

#### C5. `ey-sbom-generate`, SBOM Generator
- **Description:** Generates a CycloneDX 1.5 JSON software bill of materials (SBOM) from the repository's lockfiles and manifests, with package URLs (purl), versions, scopes and licences where available. Use when the user asks for an SBOM, CycloneDX, a bill of materials, a licence inventory or supply-chain compliance evidence. Not for vulnerability checks (use ey-dependency-audit).
- **Script:** `scripts/sbom.py`. Writes `sbom.cdx.json`, plus a markdown licence summary with `--format md`. Offline and deterministic: components are sorted and the timestamp comes from `--timestamp` or `SOURCE_DATE_EPOCH`.

### Kit: Test Intelligence

#### C6. `ey-coverage-gap-report`, Coverage Gap Report
- **Description:** Parses test coverage reports (Cobertura XML, JaCoCo XML, LCOV, Istanbul JSON summary, Salesforce Apex coverage JSON) and reports files, classes and functions below the coverage threshold, uncovered line ranges, and diff coverage for lines changed since a base branch. Use when the user asks about coverage, untested code, coverage gaps, why coverage dropped, or what to test next. Not for running tests (use ey-test-execution).
- **Script:** `scripts/coverage_gaps.py --report FILE [--report FILE…] [--threshold 80] [--diff-base main]`. Auto-detects the format. Diff coverage maps `git diff -U0` hunks to covered lines.

#### C7. `ey-test-impact-select`, Test Impact Selector
- **Description:** Selects the tests affected by a code change by mapping changed files (git diff against a base branch) to test files through naming conventions and import graphs for Python, JavaScript/TypeScript, Java and Apex, and prints ready-to-run test commands. Use when the user asks which tests to run for a change, wants faster test runs, test impact analysis, or a targeted regression scope. Not for writing tests.
- **Script:** `scripts/test_impact.py --base main [--head HEAD] [--runner auto|pytest|jest|vitest|maven|gradle|sf]`. Output: changed files, affected tests with a reason (convention or import chain), commands. Falls back to "run all" with an explanation when the mapping confidence is low.

#### C8. `ey-flaky-test-detector`, Flaky Test Detector
- **Description:** Detects flaky tests by analysing multiple JUnit-XML test result files from repeated or historical runs, reporting tests with inconsistent pass/fail outcomes, failure rates, duration variance and common failure messages. Use when the user mentions flaky, intermittent or non-deterministic tests, or CI failures that pass on retry. Not for diagnosing one specific failure (use ey-defect-resolution).
- **Script:** `scripts/flaky_tests.py --results DIR_OR_GLOB [--min-runs 3]`. Also offers `--rerun "<command>" --times N` to produce the runs locally (runs the user's test command N times, writing into a temp folder).

### Kit: Architecture & API

#### C9. `ey-repo-map`, Repository Map
- **Description:** Maps an unfamiliar repository: language breakdown, directory structure, entry points, build and test commands, frameworks detected, and an internal module dependency graph in Mermaid, written as a REPO_MAP.md onboarding draft. Use when the user is new to a codebase, asks how a repo is organised, wants an architecture overview, onboarding notes or a module dependency diagram. Not for change-impact analysis of a specific diff (use ey-dependency-analysis).
- **Script:** `scripts/repo_map.py [--depth 3] [--max-nodes 60]`. Produces `REPO_MAP.md` (to `docs/sdlc/` with `--save`) and JSON with modules and edges.

#### C10. `ey-openapi-diff`, OpenAPI Lint & Breaking-Change Diff
- **Description:** Lints OpenAPI 3.x specifications for quality issues (missing operationIds, descriptions, schemas, security schemes, inconsistent naming) and compares two spec versions to classify changes as breaking or non-breaking (removed paths or methods, new required parameters, type changes, removed response codes or fields). Use when the user asks to validate an OpenAPI or Swagger spec, check API breaking changes, compare API versions, or review an API contract. Not for generating the API implementation (use ey-api-development).
- **Script:** `scripts/openapi_diff.py lint SPEC` and `scripts/openapi_diff.py diff OLD NEW`. Handles JSON natively; YAML needs PyYAML (optional, declared in PEP 723), else it asks for JSON. Resolves local `$ref`s. `--fail-on breaking`.

### Kit: Salesforce

#### C11. `ey-apex-static-scan`, Apex & LWC Static Scan
- **Description:** Scans Salesforce Apex, triggers and Lightning Web Components for security and governor-limit risks: SOQL or DML inside loops, hardcoded record IDs, missing sharing declarations, SOQL injection, missing CRUD/FLS enforcement, test classes without assertions or using SeeAllData, and unsafe LWC DOM usage. Uses Salesforce Code Analyzer when available and built-in rules otherwise. Use when the user asks to scan Apex, review Salesforce code quality or security, check governor limits, or run PMD on Apex. Not for deploying metadata (use ey-sf-deploy-validate).
- **Script:** `scripts/apex_scan.py`. If `sf code-analyzer` exists (`sf code-analyzer run --output-file`), run it and normalise the results into the envelope. Otherwise run the built-in rules in `references/apex-rules.md` (rule IDs `EY-APEX-001…`). Also emits SARIF.

#### C12. `ey-sf-metadata-inventory`, Salesforce Metadata Inventory
- **Description:** Inventories a Salesforce DX project (sfdx-project.json and source-format metadata): counts by metadata type, Apex class-to-test and trigger mapping, LWC component dependencies, custom objects and fields, API-version consistency, and generates package.xml manifests for selected or changed components. Use when the user asks what is in a Salesforce project, needs a package.xml, wants changed metadata since a branch, or checks Apex test mapping. Not for running deployments.
- **Script:** `scripts/sf_inventory.py [--changed-since main] [--generate-manifest OUT.xml] [--api-version 62.0]`. Pure file parsing; no `sf` needed.

#### C13. `ey-sf-deploy-validate`, Salesforce Deploy Validator
- **Description:** Runs a check-only (validation) deployment of Salesforce DX metadata to a sandbox or scratch org with the sf CLI, runs the specified Apex tests, and reports component errors, test failures and code coverage in a readable summary. It never performs a real deployment. Use when the user asks to validate a Salesforce deployment, check-only deploy, test a package.xml against an org, or run QA validation in a sandbox. Not for production releases.
- **Script:** `scripts/sf_validate.py --target-org ALIAS (--manifest package.xml | --source-dir force-app) [--test-level RunSpecifiedTests --tests A,B | RunLocalTests] [--wait 30]`. Calls `sf project deploy validate … --json`. Gets org info via `sf org display --target-org ALIAS --json`; if the org can't be confirmed as a sandbox or scratch org, it exits with code 2 unless `--confirm-org-is-not-production` is passed. Never prints access tokens. Exit code 3 if `sf` is missing.
- **SKILL.md guardrail:** The agent must get the org alias from the user and must never add the confirmation flag on its own initiative.

### Kit: Delivery & Governance

#### C14. `ey-release-notes`, Release Notes Generator
- **Description:** Generates release notes and changelog sections from git history between two tags or refs, grouping Conventional Commits into features, fixes, performance, breaking changes and others, linking issue keys, and listing contributors. Use when the user asks for release notes, a changelog, what changed since the last release, or a version summary. Not for the release go/no-go assessment (use ey-release-readiness).
- **Script:** `scripts/release_notes.py [--from TAG] [--to HEAD] [--issue-pattern REGEX] [--issue-url-template URL]`. Defaults: `--from` is the latest tag and the issue pattern comes from the profile. Non-conventional commits go under "Other changes".

#### C15. `ey-traceability-matrix`, Requirements Traceability Matrix
- **Description:** Builds a requirements traceability matrix linking story or requirement IDs to commits, changed files and tests (via tags, annotations or comments), and flags stories without tests and tests without stories, as CSV and Markdown for audit and gate evidence. Use when the user asks for traceability, an RTM, audit evidence, which stories are tested, or coverage of requirements by tests. Not for code coverage percentages (use ey-coverage-gap-report).
- **Script:** `scripts/trace_matrix.py [--stories docs/sdlc/requirements] [--stories-csv export.csv] [--id-pattern REGEX] [--since TAG]`. Output: `traceability.csv` and `traceability.md` with a summary (stories total, with tests, without tests).

---

## D. How Launchpad agents use toolkits

Launchpad skills **never assume** a toolkit is installed. Their "Works with" section says: *"If the `ey-secrets-scan` skill is available, run its script as that skill describes and include the results. If it isn't, continue with manual review and mention that installing it would add deterministic scanning."* Bundles in `catalog.yaml` pair them up: for example, `sdlc-testing-security` suggests the `security-compliance` and `test-intelligence` kits.
