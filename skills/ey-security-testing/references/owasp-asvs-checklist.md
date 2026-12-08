# OWASP Top 10 (2021) × ASVS 4.0 checklist

Each category lists the ASVS 4.0 chapters it maps to, the CWE IDs to cite, what to check, search hints to find candidates quickly, and the secure fix. Search hints find *candidates*: confirm each one by tracing data from source to sink.

References: OWASP Top 10 2021 (owasp.org/Top10), OWASP ASVS 4.0.3 (owasp.org/www-project-application-security-verification-standard), CWE (cwe.mitre.org).

| OWASP 2021 | ASVS 4.0 chapters | Key CWEs |
|---|---|---|
| A01 Broken Access Control | V4 Access Control, V1.4, V12.3 (file paths), V13.1 | 284, 285, 639, 862, 863, 22, 352, 601, 200 |
| A02 Cryptographic Failures | V6 Stored Cryptography, V8 Data Protection, V9 Communication | 327, 328, 330, 916, 319, 321, 259, 326 |
| A03 Injection | V5 Validation, Sanitization and Encoding | 89, 79, 78, 77, 94, 90, 643, 917, 943, 1336 |
| A04 Insecure Design | V1 Architecture, V11 Business Logic, V12.1 (uploads) | 840, 434, 770, 799, 209, 501 |
| A05 Security Misconfiguration | V14 Configuration, V13 API | 16, 611, 942, 614, 1004, 489, 548 |
| A06 Vulnerable and Outdated Components | V14.2 Dependency, V1.14 | 1104, 1035, 937 |
| A07 Identification and Authentication Failures | V2 Authentication, V3 Session Management | 287, 307, 384, 521, 613, 640, 798, 295 |
| A08 Software and Data Integrity Failures | V5.5 Deserialization, V10 Malicious Code, V14.2 | 502, 915, 829, 494, 345 |
| A09 Security Logging and Monitoring Failures | V7 Error Handling and Logging | 778, 117, 532, 223 |
| A10 Server-Side Request Forgery | V12.6, V5.2.6 | 918 |

---

## A01 Broken Access Control
**Check**
- Every endpoint, route, GraphQL resolver, message handler and Apex entry point enforces authentication *and* authorisation on the server. Deny by default. (ASVS 4.1.1, 4.1.3, 4.1.5)
- Object-level checks: the record requested belongs to (or is shared with) the caller. IDs from the URL or body are never trusted alone (IDOR, CWE-639). (ASVS 4.2.1)
- Function-level checks: admin actions aren't reachable by changing a URL or a hidden field (CWE-862/863).
- Path traversal: user input in file paths is normalised and kept inside an allowed base directory (CWE-22). (ASVS 12.3.1)
- CSRF protection on state-changing requests for cookie-based sessions; `SameSite` cookies (CWE-352). (ASVS 4.2.2)
- Open redirects: redirect targets are allow-listed (CWE-601). (ASVS 5.1.5)
- CORS doesn't reflect arbitrary origins with credentials.

**Search hints:** `@PermitAll`, `permitAll()`, `AllowAnonymous`, routes without auth middleware, `findById(` with a request ID, `req.params.id`, `../`, `Paths.get(`, `path.join(` with request data, `redirect(`, `sendRedirect(`, `csrf().disable()`, `Access-Control-Allow-Origin`.

**Fix:** central authorisation (Spring Security method security `@PreAuthorize`, ASP.NET policies, middleware), queries scoped to the owner (`WHERE id = ? AND owner_id = ?`), canonicalise and check file paths, framework CSRF tokens, allow-listed redirects.

## A02 Cryptographic Failures
**Check**
- No weak algorithms: MD5, SHA-1 for security purposes, DES, 3DES, RC4, ECB mode (CWE-327/328). (ASVS 6.2.2, 6.2.5)
- Passwords hashed with bcrypt, scrypt, Argon2id or PBKDF2 with a proper work factor, never plain hashes (CWE-916). (ASVS 2.4.1)
- Security-relevant randomness from a CSPRNG (`SecureRandom`, `secrets`, `crypto.randomBytes`, `RandomNumberGenerator`, `Crypto.getRandomInteger`), not `Math.random` / `Random` (CWE-330). (ASVS 6.3.1)
- Keys and IVs not hardcoded (CWE-321); IVs and nonces not reused.
- TLS everywhere: no `http://` for sensitive calls, no disabled certificate validation (CWE-319, CWE-295). (ASVS 9.1.1, 9.2.1)
- Sensitive data (personal, financial, health) classified, minimised, and encrypted at rest where required; not cached in browsers or logged. (ASVS 8.1, 8.2, 8.3)

**Search hints:** `MD5`, `SHA1`, `SHA-1`, `DES`, `ECB`, `Math.random`, `new Random(`, `random.random`, `verify=False`, `rejectUnauthorized: false`, `TrustAllCerts`, `ServerCertificateValidationCallback`, `http://`, `NODE_TLS_REJECT_UNAUTHORIZED`.

**Fix:** use the platform's vetted libraries and modern defaults (AES-GCM, SHA-256+, Argon2id/bcrypt), a key management service or vault for keys, and enforce TLS 1.2+ with validation on.

## A03 Injection
**Check**
- SQL / JPQL / HQL / ORM raw queries use parameters, never string concatenation or interpolation (CWE-89). (ASVS 5.3.4)
- NoSQL queries don't accept operator objects from user input (`{"$ne": null}`) (CWE-943).
- OS commands: no shell with user input; argument arrays with `shell=False` (CWE-78). (ASVS 5.3.8)
- XSS: output is context-encoded; no `innerHTML`, `dangerouslySetInnerHTML`, `v-html`, `[innerHTML]`, `bypassSecurityTrust*` or `th:utext` with untrusted data (CWE-79). (ASVS 5.3.3)
- Code and expression evaluation: no `eval`, `new Function`, `ScriptEngine`, SpEL/OGNL/EL built from input (CWE-94, CWE-917).
- Template injection: user input isn't used as a template (CWE-1336). LDAP (CWE-90) and XPath (CWE-643) filters are escaped.
- Input validation at trust boundaries with allow-lists (type, length, range, format). (ASVS 5.1.3)

**Search hints:** `"SELECT ` + `+`, `f"SELECT`, `${` inside SQL strings, `createQuery(` / `createNativeQuery(` with concatenation, `.raw(`, `execute(` with `%` formatting, `Runtime.exec`, `ProcessBuilder`, `subprocess` with `shell=True`, `child_process.exec`, `eval(`, `innerHTML`, `dangerouslySetInnerHTML`, `v-html`, `|safe`, `Html.Raw`.

**Fix:** prepared statements / ORM parameters, argument arrays without a shell, framework auto-escaping and sanitisers (DOMPurify) where HTML is truly needed, allow-list validation.

## A04 Insecure Design
**Check**
- Business rules enforced server-side (prices, quantities, discounts, workflow states) and not trusted from the client (CWE-840). (ASVS 11.1)
- Rate limits and anti-automation on login, password reset, OTP, signup and expensive operations (CWE-770, CWE-799). (ASVS 11.1.4, 2.2.1)
- File uploads: type checked by content, size-limited, stored outside the web root, renamed, never executed (CWE-434). (ASVS 12.1, 12.2, 12.5)
- Errors don't reveal stack traces, queries or internal identifiers to users (CWE-209). (ASVS 7.4.1)
- Multi-step flows can't be skipped or replayed; idempotency keys for payments.

**Search hints:** price or total taken from the request body, `MultipartFile`, `multer`, `IFormFile`, upload directories under `static/` or `public/`, `printStackTrace`, `e.getMessage()` returned in responses, `DEBUG=True`.

**Fix:** recalculate on the server, add rate limiting middleware, validate and quarantine uploads, return generic error messages with a correlation ID.

## A05 Security Misconfiguration
**Check**
- Debug modes, stack traces, actuator / admin endpoints and directory listings disabled or protected in non-local profiles (CWE-489, CWE-548). (ASVS 14.3)
- Security headers: `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options`, frame protection. (ASVS 14.4)
- Cookies: `Secure`, `HttpOnly`, `SameSite` (CWE-614, CWE-1004). (ASVS 3.4)
- XML parsers have external entities and DTDs disabled (XXE, CWE-611). (ASVS 5.5.2)
- CORS: no `*` with credentials, no reflected origin (CWE-942).
- Default credentials, sample apps and unused features removed. Infrastructure-as-code: no public buckets, open security groups (`0.0.0.0/0` on admin ports), or containers running as root.

**Search hints:** `management.endpoints.web.exposure.include=*`, `DEBUG = True`, `app.UseDeveloperExceptionPage()` outside development, `DocumentBuilderFactory`, `XMLInputFactory`, `lxml` with `resolve_entities`, `cors({ origin: true`, `allowedOrigins("*")`, `USER root`, `0.0.0.0/0`, `public-read`.

**Fix:** environment-specific configuration with secure defaults, a security-headers middleware (Spring Security, Helmet, ASP.NET middleware), hardened XML factories, least-privilege infrastructure.

## A06 Vulnerable and Outdated Components
**Check**
- Dependencies with known CVEs (from `ey-dependency-audit`), unmaintained libraries, unpinned versions, and lockfiles that aren't committed (CWE-1104, CWE-1035). (ASVS 14.2.1)
- Front-end scripts from CDNs without Subresource Integrity (also A08).
- Runtime and base images out of support (end-of-life Java, Node, Python, .NET versions; `latest` image tags).

**Fix:** upgrade to the fixed version from the advisory, pin and commit lockfiles, enable automated dependency updates, remove unused dependencies.

## A07 Identification and Authentication Failures
**Check**
- No hardcoded credentials (CWE-798); secrets come from a vault or environment. (ASVS 2.10.4)
- Brute-force protection and lockout or throttling (CWE-307). (ASVS 2.2.1)
- Password policy (length ≥ 12, breached-password check) rather than composition rules (CWE-521). (ASVS 2.1)
- Session IDs regenerated on login (CWE-384), expire on logout and inactivity (CWE-613), never in URLs. (ASVS 3.2, 3.3)
- JWTs: signature verified, `alg: none` rejected, algorithm pinned, `exp`/`aud`/`iss` validated, secrets strong. (ASVS 3.5)
- Password reset tokens are random, single-use and short-lived (CWE-640). (ASVS 2.5)
- MFA available for privileged users.

**Search hints:** `password =`, `jwt.decode(` without verify, `verify_signature: False`, `algorithms=["none"]`, `ignoreExpiration`, `session.setMaxInactiveInterval`, `rememberMe`, login handlers without rate limiting.

**Fix:** use the framework's identity provider integration (OIDC), vetted JWT libraries with explicit algorithms and claims checks, session fixation protection, rate limiting.

## A08 Software and Data Integrity Failures
**Check**
- No deserialisation of untrusted data with native serialisers: Java `ObjectInputStream`, Python `pickle` / `yaml.load` without `SafeLoader`, .NET `BinaryFormatter`, `TypeNameHandling.All` in Json.NET (CWE-502). (ASVS 5.5.1, 5.5.3)
- Mass assignment: request bodies bound straight onto entities with privileged fields (`isAdmin`, `role`, `price`) (CWE-915). (ASVS 5.1.2)
- Scripts and packages from untrusted sources or without integrity checks (CWE-829, CWE-494); CI pipelines that run untrusted code with secrets.
- Signed updates and webhooks verify their signatures (CWE-345).

**Search hints:** `ObjectInputStream`, `readObject`, `pickle.loads`, `yaml.load(`, `BinaryFormatter`, `TypeNameHandling`, `@RequestBody` straight to an `@Entity`, `Object.assign(user, req.body)`, `<script src="http` without `integrity`, `curl | sh` in CI.

**Fix:** JSON with explicit DTOs and allow-listed fields, safe loaders, signature verification, pinned actions and SRI hashes.

## A09 Security Logging and Monitoring Failures
**Check**
- Security events logged: login success and failure, access denied, input validation failures, admin actions (CWE-778). (ASVS 7.1.3, 7.2)
- No secrets, tokens, passwords or full personal data in logs (CWE-532). (ASVS 7.1.1, 7.1.2)
- Log injection prevented: user input encoded or structured logging used (CWE-117). (ASVS 7.3.1)
- Exceptions not swallowed silently on security paths.

**Search hints:** `log.*(password`, `log.*(token`, `console.log(req.body`, `logger.info(f"...{request`, `catch (Exception e) {}`, `except: pass`.

**Fix:** structured logging with redaction filters, a security audit log, alerts on repeated failures.

## A10 Server-Side Request Forgery
**Check**
- Server-side fetches of URLs or hosts from user input (webhooks, image fetchers, PDF renderers, import-from-URL) validate against an allow-list of schemes, hosts and ports, and block internal and metadata addresses (`169.254.169.254`, `localhost`, private ranges) after DNS resolution (CWE-918). (ASVS 12.6.1, 5.2.6)
- Redirects aren't followed blindly on such fetches.

**Search hints:** `RestTemplate`, `WebClient`, `HttpClient`, `requests.get(`, `urllib.request.urlopen(`, `fetch(`, `axios(` where the URL comes from request data; Apex `HttpRequest.setEndpoint(` with a parameter.

**Fix:** allow-list destinations, resolve and check the IP, disable redirects, use a dedicated egress proxy. In Salesforce, use Named Credentials with fixed endpoints.

---

## Salesforce (Apex, Visualforce, LWC)

| Issue | CWE | OWASP 2021 |
|---|---|---|
| Missing CRUD/FLS enforcement | 862, 863 | A01 |
| `without sharing` or missing sharing declaration on user-facing code | 284, 639 | A01 |
| SOQL / SOSL injection | 89, 943 | A03 |
| XSS in Visualforce, Aura or LWC | 79 | A03 |
| Open redirect via `PageReference` | 601 | A01 |
| Secrets in code, custom settings or custom labels | 798 | A07 |
| CSRF in Visualforce actions on page load | 352 | A01 |
| Over-permissive guest user access | 284 | A01 |

### CRUD and FLS
- Queries in code reachable by users run in user mode: `WITH USER_MODE` (preferred), `WITH SECURITY_ENFORCED`, or results filtered with `Security.stripInaccessible(AccessType.READABLE, records)`.
- DML in user mode: `insert as user records;`, `Database.insert(records, AccessLevel.USER_MODE)`, or `stripInaccessible(AccessType.CREATABLE|UPDATABLE)` first. Check `isDeletable()` before deletes if not in user mode.
- Entry points to check first: `@AuraEnabled`, `@RemoteAction`, `@RestResource`, `@InvocableMethod`, `webservice`, Visualforce controllers and extensions.
- **Search hints:** `@AuraEnabled` methods containing `[SELECT` without `USER_MODE` / `SECURITY_ENFORCED`; `insert `, `update `, `delete `, `Database.` in those classes.

### Sharing
- Every class declares `with sharing`, `inherited sharing` or (justified, commented) `without sharing`. Classes with `@AuraEnabled` or REST methods are `with sharing` unless there is a documented reason.
- `without sharing` helpers aren't callable with user-controlled IDs.
- **Search hints:** `public class` / `global class` lines without `sharing`; `without sharing`.

### SOQL and SOSL injection
- Dynamic queries (`Database.query`, `Database.countQuery`, `Search.query`) use bind variables (`:var` or `Database.queryWithBinds(query, bindMap, AccessLevel.USER_MODE)`), never concatenated user input.
- Field and object names from input are validated against `Schema.getGlobalDescribe()` / an allow-list; `String.escapeSingleQuotes` is a fallback for values only, not for identifiers.
- **Search hints:** `Database.query(` with `+`, `Search.query(` with `+`, `'\'' +`.

### Visualforce, Aura and LWC
- Visualforce: no `escape="false"` with user data; use `JSENCODE`, `HTMLENCODE`, `URLENCODE` in the right context. No DML in a page `action` attribute (CSRF).
- LWC: no `lwc:dom="manual"` with `innerHTML` of untrusted data; no `eval`. Third-party libraries loaded as static resources, not from CDNs.
- Aura: no `$A.util.sanitize` bypass; avoid `aura:unescapedHtml` with user input.
- **Search hints:** `escape="false"`, `innerHTML`, `lwc:dom="manual"`, `unescapedHtml`.

### Configuration and secrets
- Credentials in Named Credentials or protected custom metadata, never in Apex, custom labels or public custom settings.
- Callouts use Named Credentials, not hardcoded endpoints with credentials.
- Guest user profiles and Experience Cloud sites expose only what's needed; no `without sharing` code reachable by guests.
- Debug statements don't log record data or tokens.

---

## Secrets (all stacks)
Use `ey-secrets-scan` output first. Manually check: configuration files (`application*.yml`, `appsettings*.json`, `.env*` committed, `settings.py`), CI files, Dockerfiles, infrastructure-as-code variables, test fixtures, and notebooks. Every finding is reported redacted (first 4 characters at most) with the advice to rotate first.
