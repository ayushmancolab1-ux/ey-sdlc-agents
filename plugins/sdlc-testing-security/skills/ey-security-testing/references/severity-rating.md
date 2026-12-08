# Severity rating (CVSS-like)

The rating is CVSS-*like*: it uses the same factors as CVSS 3.1 so that results feel familiar, but a short points method keeps it consistent between reviewers. If the project or a scanner supplies a real CVSS score (for example, a dependency advisory), use that score's band and cite the vector.

## Step 1: score the exploitability

| Factor | Value | Points |
|---|---|---|
| **Attack vector** | Network (reachable over HTTP or an API) | 3 |
| | Adjacent / internal network only | 2 |
| | Local (needs a shell, the device or the repository) | 1 |
| **Privileges required** | None (anonymous, guest user) | 3 |
| | Low (any authenticated user) | 2 |
| | High (admin, system integration user) | 1 |
| **User interaction** | None | 2 |
| | Required (victim must click or open something) | 1 |

Exploitability = sum (3–8).

## Step 2: score the impact

Score confidentiality, integrity and availability, and take the **highest** one.

| Impact | Meaning | Points |
|---|---|---|
| High | All data of a type or other tenants' data readable or changeable, code execution, account takeover, full outage | 3 |
| Medium | Limited data of other users, partial modification, degraded service | 2 |
| Low | Minor information disclosure (versions, internal paths), no direct data access | 1 |
| None | Hardening gap with no direct impact | 0 |

## Step 3: map to severity

| Exploitability + impact | Severity | Typical response |
|---|---|---|
| 10–11 | **Critical** | Blocks release. Fix immediately; consider rotating credentials or disabling the feature |
| 8–9 | **High** | Blocks release unless a risk acceptance is signed off |
| 5–7 | **Medium** | Fix in the current or next sprint; doesn't block on its own |
| ≤ 4, or impact 0 | **Low** | Backlog hardening item |

**Overrides** (apply after the table):
- A real, valid secret committed to the repository is at least **High**, and **Critical** if it grants production or broad access.
- Remote code execution, SQL injection reachable without authentication, or authentication bypass is **Critical**.
- A finding that is only exploitable with a control that's already compensating (a gateway rule, a framework default) drops one level; say which control and how to verify it.
- Test-only code, sample code and dead code drop one level, but are never removed from the report.

## Confidence

| Confidence | Use when |
|---|---|
| High | You traced input from source to sink and found no control on the path |
| Medium | The path looks reachable, but depends on configuration or code you couldn't see |
| Low | Pattern match only (scanner hit, suspicious idiom); needs a human check |

Severity and confidence are independent: a Critical finding with low confidence is still listed as Critical, with a note on what to verify.

## Worked examples

| Finding | AV | PR | UI | Impact | Score | Severity |
|---|---|---|---|---|---|---|
| SQL injection in a public search endpoint (CWE-89) | 3 | 3 | 2 | 3 | 11 | Critical |
| IDOR: any logged-in user reads any invoice by ID (CWE-639) | 3 | 2 | 2 | 3 | 10 | Critical |
| `@AuraEnabled` method without FLS returns salary field to internal users (CWE-862) | 3 | 2 | 2 | 2 | 9 | High |
| Stored XSS in a comment field, admin must view it (CWE-79) | 3 | 2 | 1 | 3 | 9 | High |
| SSRF in a webhook tester, admin only (CWE-918) | 3 | 1 | 2 | 3 | 9 | High |
| Passwords hashed with unsalted SHA-256 (CWE-916) | 1 | 1 | 2 | 3 | 7 | Medium (rises if the hashes are reachable) |
| Missing rate limit on login (CWE-307) | 3 | 3 | 2 | 0 | 8 → | High by table; drop to Medium if an upstream gateway throttles (state it) |
| Stack trace returned in API error responses (CWE-209) | 3 | 3 | 2 | 1 | 9 → | Treat as Medium: impact is information disclosure only |
| Missing `X-Content-Type-Options` header (CWE-16) | 3 | 3 | 1 | 0 | – | Low |
| `Math.random` used for a non-security UI ID | – | – | – | 0 | – | Not a finding (note as Info if useful) |

When the table and judgement disagree (as in the last rows), write the severity you chose and one sentence of reasoning. Consistency comes from stating the reasoning, not from the arithmetic alone.

## Required fields per finding
- ID (`SEC-001` …), title, severity, confidence
- CWE ID and name, OWASP 2021 category, ASVS section
- Location(s) `file:line`, and the source → sink path in one line
- Description of the attack in words (no exploit code or payloads)
- Recommended fix with a snippet in the project's language, and a test to verify it
- Source: manual review or the scanner and its rule ID
