# Secrets scan rules

This table mirrors the `RULES` table in `scripts/secrets_scan.py`. The script is the source of truth; a test checks that the two match.

| Rule | Detects | Severity | Confidence |
|---|---|---|---|
| EY-SEC-001 | AWS access key ID | high | high |
| EY-SEC-002 | AWS secret access key | critical | medium |
| EY-SEC-003 | Azure storage account key or connection string | critical | high |
| EY-SEC-004 | GCP service-account private key | critical | high |
| EY-SEC-005 | GitHub token | high | high |
| EY-SEC-006 | GitLab personal access token | high | high |
| EY-SEC-007 | Slack token | high | high |
| EY-SEC-008 | Stripe live key | critical | high |
| EY-SEC-009 | JSON Web Token | medium | medium |
| EY-SEC-010 | Private key (PEM) | critical | high |
| EY-SEC-011 | Credentials in a connection URL | high | high |
| EY-SEC-012 | Password in a JDBC/ODBC connection string | high | high |
| EY-SEC-013 | Salesforce session ID | critical | high |
| EY-SEC-014 | Generic secret assignment (high entropy) | medium | medium |

## How matching works
- Each line is checked against every rule. A value reported by a specific rule is not reported again by the generic rule EY-SEC-014.
- **EY-SEC-014** (generic `password|secret|token|api_key… = "value"`) only fires when the value has Shannon entropy ≥ `--min-entropy` (default 3.5 bits/char) and isn't an obvious placeholder (`${VAR}`, `<value>`, `changeme`, `example…`, `xxxx`).
- Files larger than 2 MB and binary files are skipped. `.git`, `node_modules`, `dist`, `build`, `target` and `.venv` are always skipped, and `.gitignore` is honoured.
- `--history N` scans only the lines *added* in the last N commits (`git log -p`). Findings carry the commit SHA.

## Output safety
Findings never contain a full secret. `match` keeps the first 4 characters, and `fingerprint` is the SHA-256 of the full value, so you can allowlist a value without storing it.

## Allowlist (`.ey-agents/secrets-allowlist.yaml`)
```yaml
paths: ["test/fixtures/**", "docs/examples/*.md"]   # path globs
rules: ["EY-SEC-009"]                               # rule IDs to ignore
fingerprints: ["<sha256 from the JSON output>"]     # one specific value
```
Commit the allowlist, and review changes to it as carefully as code: every entry is an accepted risk.

## Triage guide
| Situation | Action |
|---|---|
| Real credential in the working tree | Rotate or revoke it **first**, then move it to a secret store or environment variable, then remove it from code |
| Real credential only in history | Rotate it, then consider rewriting history (`git filter-repo`) with the repo owner's approval |
| Test fixture or documented example | Add a path glob or fingerprint to the allowlist |
| Random-looking non-secret (hash, ID) | Add its fingerprint to the allowlist |
