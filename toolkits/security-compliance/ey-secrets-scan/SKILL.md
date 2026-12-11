---
name: ey-secrets-scan
description: >-
  Scans the repository (and optionally recent git history) for hardcoded secrets such as cloud keys, tokens,
  private keys, connection strings, passwords and Salesforce session IDs, using pattern rules plus entropy
  checks, with redacted output and SARIF for code scanning. Use when the user asks to check for secrets,
  leaked credentials, API keys or passwords in code, or runs a pre-commit or pre-release security check.
  Not for dependency vulnerabilities (use ey-dependency-audit).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only). Optional: git, for --history. No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "security-compliance"
  owner: "ey-sdlc-agents"
---

# Secrets Scanner
Finds hardcoded credentials deterministically and reports them redacted, so they can be rotated before they leak further.

## When to use
- "Check this repo for secrets", "did I commit an API key?", "scan for leaked passwords".
- Before a commit, PR, release or the code gate.
- When **ey-security-testing** or **ey-code-review** needs deterministic secret findings.

## When not to use
- Vulnerable third-party libraries: use **ey-dependency-audit**.
- A broad OWASP review: use **ey-security-testing**, which runs this scan as one input.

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
2. Run a working-tree scan with `--format json`. Add `--history 50` when the user worries something was committed in the past. Add `--save` to keep the report under `.ey-agents/reports/ey-secrets-scan/`.
3. Read `summary` first, then `findings`. Each finding has `rule`, `severity`, `file`, `line`, `match` (4 characters only) and `fingerprint`.
4. Triage each finding with [the rules and triage guide](references/rules.md):
   - **Real secret:** tell the user to **rotate or revoke it first**. Removing it from code is not enough once it is in git history. Then move it to a secret store or environment variable.
   - **False positive or test fixture:** propose an entry for `.ey-agents/secrets-allowlist.yaml` (path glob, rule ID or fingerprint) and let the user approve it.
5. For GitHub code scanning, also produce SARIF with `--format sarif --output secrets.sarif`.

## Scripts
Run `python3 scripts/secrets_scan.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/secrets_scan.py --path <repo> --format json
python3 scripts/secrets_scan.py --path <repo> --history 50 --fail-on high --format json
python3 scripts/secrets_scan.py --path <repo> --format sarif --output secrets.sarif
```
- Exit codes: `0` means no findings at or above `--fail-on`, `1` means there are some, `2` means a usage error, `3` means git is missing (only with `--history`).
- JSON: `summary.files_scanned`, `summary.by_severity` and `summary.suppressed`; `findings[]` uses the standard envelope plus `match`, `fingerprint` and, for history findings, `commit`.

## Output
- A chat summary: counts by severity, then a table of findings (file:line, rule, redacted match) and the recommended action for each.
- Optional saved reports: `.ey-agents/reports/ey-secrets-scan/<YYYYMMDD-HHMM>.{json,md,sarif}`.

## Guardrails
- Never print, copy or reconstruct a full secret. Use only the redacted `match` and the `fingerprint`.
- Never add allowlist entries without the user's approval. Each one is an accepted risk.
- Don't rewrite git history yourself. Recommend it, and let the repository owner decide.
- The script is read-only and makes no network calls. Keep it that way: don't test found credentials against live services.

## Works with
- **ey-security-testing** and **ey-code-review** fold these findings into their reports.
- **ey-dependency-audit** covers library vulnerabilities, and **ey-sbom-generate** builds the component inventory.
