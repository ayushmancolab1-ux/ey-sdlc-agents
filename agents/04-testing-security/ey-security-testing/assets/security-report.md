# Security report: <repository or scope>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Scope | <whole repository / `src/payments/` / `git diff main...HEAD`: N files> |
| Commit | `<short sha>` on `<branch>` |
| Stack | <languages, frameworks, platform> |
| Standards | OWASP Top 10 2021, OWASP ASVS 4.0.3 <+ security-owasp pack rule IDs if loaded> |
| Scanners run | <ey-secrets-scan, ey-dependency-audit (online/offline), ey-apex-static-scan, or "none installed"> |
| Machine reports | `.ey-agents/reports/<skill>/<timestamp>.sarif` … |
| **Release recommendation** | **No open Critical/High** / **Blocked by N Critical/High findings** |

> Static analysis of the local repository only. No live systems were scanned or tested, and no exploit code was run.

## Summary
<3–5 sentences: overall posture, the most serious risks, and what must change before release.>

| Critical | High | Medium | Low |
|---|---|---|---|
| 0 | 0 | 0 | 0 |

### By OWASP category

| Category | Findings | Highest severity |
|---|---|---|
| A01 Broken Access Control | 0 | – |
| A02 Cryptographic Failures | 0 | – |
| A03 Injection | 0 | – |
| A04 Insecure Design | 0 | – |
| A05 Security Misconfiguration | 0 | – |
| A06 Vulnerable and Outdated Components | 0 | – |
| A07 Identification and Authentication Failures | 0 | – |
| A08 Software and Data Integrity Failures | 0 | – |
| A09 Security Logging and Monitoring Failures | 0 | – |
| A10 Server-Side Request Forgery | 0 | – |
| Salesforce CRUD/FLS, sharing, SOQL injection | 0 | – |

## Findings

### SEC-001 <short title, e.g. "SQL injection in order search">
- **Severity / confidence:** Critical / high (score: AV 3 + PR 3 + UI 2 + impact 3 = 11)
- **CWE:** CWE-89 Improper Neutralization of Special Elements used in an SQL Command
- **OWASP / ASVS:** A03 Injection / V5.3.4
- **Location(s):** `src/main/java/com/acme/orders/OrderRepository.java:48`
- **Data flow:** `GET /orders?q=` → `OrderController.search(q)` → string-concatenated JPQL in `OrderRepository.search`
- **Description:** <how an attacker could abuse it, in words; no payloads>
- **Recommended fix:**
  ```java
  <secure snippet, e.g. a parameterised query>
  ```
- **Verify with:** <the test to add, e.g. a repository test with a quote in the search term>
- **Source:** Manual review / <scanner> rule `<ID>`

<!-- repeat per finding, ordered by severity then confidence -->

## Secrets
<From ey-secrets-scan or manual search. Redacted: rule, `file:line`, first 4 characters at most. "Rotate first" note for every true positive. Or "None found".>

| Rule | Location | Preview | Status |
|---|---|---|---|
| <generic-password> | `config/application-dev.yml:12` | `ab12…` | True positive: rotate, then move to a vault |

## Vulnerable dependencies
<From ey-dependency-audit: package, installed version, advisory ID, severity, fixed version. Or the reason it wasn't run.>

| Package | Version | Advisory | Severity | Fixed in |
|---|---|---|---|---|
| | | | | |

## Dismissed scanner results
| Scanner / rule | Location | Reason |
|---|---|---|
| | | <false positive because …> |

## Not covered
<Areas outside the scope or that need a different test: runtime configuration, infrastructure not in the repository, penetration testing of live systems, third-party services.>

## Next steps
1. <Fix SEC-001 and SEC-002 before release; hand to ey-defect-resolution with a regression test each.>
2. <Rotate the exposed credential.>
3. <Re-run this review and the scanners after the fixes; attach the report to the release gate.>
