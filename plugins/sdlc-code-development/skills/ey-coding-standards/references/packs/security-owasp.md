> **REPLACE WITH HCL OFFICIAL**: industry-default content until HCL's official guidelines are supplied.

# Secure Coding Standards Pack (`security-owasp`)

Language-neutral secure-coding rules mapped to the [OWASP Top 10 2021](https://owasp.org/Top10/) and the [OWASP ASVS 4.0.3](https://owasp.org/www-project-application-security-verification-standard/) requirement IDs. Load this pack for every project. Language packs repeat the most common items in stack-specific form (for example `HCL-JAVA-023`, `HCL-PY-015`, `HCL-SF-002`); cite the more specific rule when both apply. These rules support code review and standards checks. They don't replace a security assessment (`ey-security-testing`).

Cite rules by ID (for example `HCL-SEC-004`). None of these rules is a safe mechanical fix: `fix` mode always lists them for a human.

## Rule index

| ID | Rule | Severity | Category | OWASP 2021 |
|---|---|---|---|---|
| HCL-SEC-001 | Enforce authorisation server-side, deny by default | error | security | A01 |
| HCL-SEC-002 | Check object ownership on every access | error | security | A01 |
| HCL-SEC-003 | Protect cookie-authenticated state changes from CSRF | error | security | A01 |
| HCL-SEC-004 | Keep user input out of file paths | error | security | A01 |
| HCL-SEC-005 | Allowlist redirect targets | warn | security | A01 |
| HCL-SEC-006 | Hash passwords with an adaptive algorithm | error | security | A02 |
| HCL-SEC-007 | Use vetted algorithms and a CSPRNG | error | security | A02 |
| HCL-SEC-008 | TLS everywhere; never disable certificate checks | error | security | A02 |
| HCL-SEC-009 | Parameterise every query | error | security | A03 |
| HCL-SEC-010 | Encode output for its context | error | security | A03 |
| HCL-SEC-011 | Never build shell commands from input | error | security | A03 |
| HCL-SEC-012 | Validate input against an allowlist; bind DTOs explicitly | warn | security | A03, A08 |
| HCL-SEC-013 | Disable XML external entities | error | security | A05 |
| HCL-SEC-014 | Set security headers | warn | security | A05 |
| HCL-SEC-015 | Restrict CORS to known origins | error | security | A05 |
| HCL-SEC-016 | Return generic errors; never expose stack traces | warn | error-handling | A05 |
| HCL-SEC-017 | Pin, lock and scan dependencies | warn | security | A06 |
| HCL-SEC-018 | Keep secrets in a secret store | error | security | A07 |
| HCL-SEC-019 | Harden session cookies | error | security | A07 |
| HCL-SEC-020 | Verify tokens fully | error | security | A07 |
| HCL-SEC-021 | Rate-limit authentication and costly endpoints | warn | security | A07 |
| HCL-SEC-022 | Never deserialise untrusted data into objects | error | security | A08 |
| HCL-SEC-023 | Log security events without sensitive data | warn | logging | A09 |
| HCL-SEC-024 | Allowlist server-side outbound requests | error | security | A10 |

## Rules

### HCL-SEC-001: Enforce authorisation server-side, deny by default
- **Severity:** error · **Category:** security · **Maps to:** A01:2021, ASVS V4.1.1, V4.1.5
- **Rationale:** Hidden buttons are not access control; every endpoint must check permissions and fail closed.

**Bad**
```java
@DeleteMapping("/users/{id}") void delete(@PathVariable long id) { users.delete(id); } // UI hides the button
```
**Good**
```java
@PreAuthorize("hasRole('ADMIN')") @DeleteMapping("/users/{id}") void delete(@PathVariable long id) { users.delete(id); }
// plus: anyRequest().authenticated() as the default in the security filter chain
```

### HCL-SEC-002: Check object ownership on every access
- **Severity:** error · **Category:** security · **Maps to:** A01:2021, ASVS V4.2.1
- **Rationale:** Guessable IDs let one user read another's records (IDOR) unless ownership is checked.

**Bad**
```ts
app.get("/invoices/:id", async (req, res) => res.json(await db.invoice.findUnique({ where: { id: req.params.id } })));
```
**Good**
```ts
const invoice = await db.invoice.findFirst({ where: { id: req.params.id, ownerId: req.user.id } });
if (!invoice) return res.sendStatus(404);
```

### HCL-SEC-003: Protect cookie-authenticated state changes from CSRF
- **Severity:** error · **Category:** security · **Maps to:** A01:2021, ASVS V4.2.2
- **Rationale:** Browsers attach cookies to cross-site requests; use framework CSRF tokens plus `SameSite`.

**Bad**
```java
http.csrf(csrf -> csrf.disable()); // app uses session cookies
```
**Good**
```java
http.csrf(Customizer.withDefaults()); // disable only for stateless bearer-token APIs
```

### HCL-SEC-004: Keep user input out of file paths
- **Severity:** error · **Category:** security · **Maps to:** A01:2021, ASVS V12.3.1
- **Rationale:** `../` sequences escape the intended directory (path traversal).

**Bad**
```python
return open(f"/srv/reports/{request.args['name']}", "rb").read()
```
**Good**
```python
base = Path("/srv/reports").resolve(); target = (base / name).resolve()
if not target.is_relative_to(base): raise PermissionDeniedError(name)
```

### HCL-SEC-005: Allowlist redirect targets
- **Severity:** warn · **Category:** security · **Maps to:** A01:2021, ASVS V5.1.5
- **Rationale:** Open redirects turn a trusted domain into a phishing link.

**Bad**
```ts
res.redirect(req.query.returnUrl as string);
```
**Good**
```ts
const target = String(req.query.returnUrl ?? "/");
res.redirect(target.startsWith("/") && !target.startsWith("//") ? target : "/");
```

### HCL-SEC-006: Hash passwords with an adaptive algorithm
- **Severity:** error · **Category:** security · **Maps to:** A02:2021, ASVS V2.4.1
- **Rationale:** Fast hashes are brute-forced in hours; use Argon2id, scrypt, bcrypt or PBKDF2 with a salt.

**Bad**
```java
String hash = DigestUtils.sha256Hex(password);
```
**Good**
```java
PasswordEncoder encoder = PasswordEncoderFactories.createDelegatingPasswordEncoder(); // bcrypt by default
String hash = encoder.encode(password);
```

### HCL-SEC-007: Use vetted algorithms and a CSPRNG
- **Severity:** error · **Category:** security · **Maps to:** A02:2021, ASVS V6.2.2, V6.2.5, V6.3.1
- **Rationale:** MD5, SHA-1, DES and ECB mode are broken; `Math.random` and `random` are predictable.

**Bad**
```python
token = str(random.randint(0, 10**9)); cipher = AES.new(key, AES.MODE_ECB)
```
**Good**
```python
token = secrets.token_urlsafe(32); cipher = AESGCM(key)  # authenticated encryption, random 96-bit nonce per message
```

### HCL-SEC-008: TLS everywhere; never disable certificate checks
- **Severity:** error · **Category:** security · **Maps to:** A02:2021, A07:2021, ASVS V9.1.1, V9.2.1
- **Rationale:** Turning off verification "for testing" ships to production and allows interception.

**Bad**
```python
requests.post(url, json=payload, verify=False)
```
**Good**
```python
requests.post(url, json=payload, timeout=10)  # verify defaults to True; add a private CA via REQUESTS_CA_BUNDLE
```

### HCL-SEC-009: Parameterise every query
- **Severity:** error · **Category:** security · **Maps to:** A03:2021, ASVS V5.3.4, V5.3.5
- **Rationale:** Concatenated SQL, NoSQL, LDAP and SOQL are injectable; placeholders are not.

**Bad**
```java
jdbc.query("SELECT * FROM users WHERE email = '" + email + "'", mapper);
```
**Good**
```java
jdbc.query("SELECT * FROM users WHERE email = ?", mapper, email);
```

### HCL-SEC-010: Encode output for its context
- **Severity:** error · **Category:** security · **Maps to:** A03:2021, ASVS V5.3.3, V5.2.1
- **Rationale:** Rely on auto-escaping templates; sanitise with a vetted library when HTML is required (XSS).

**Bad**
```html
<div th:utext="${comment.body}"></div>
```
**Good**
```html
<div th:text="${comment.body}"></div>
```

### HCL-SEC-011: Never build shell commands from input
- **Severity:** error · **Category:** security · **Maps to:** A03:2021, ASVS V5.3.8
- **Rationale:** Shell metacharacters in input run attacker commands; pass an argument array without a shell.

**Bad**
```ts
exec(`convert ${req.body.file} out.png`);
```
**Good**
```ts
execFile("convert", [safeUploadPath, "out.png"], { timeout: 30_000 });
```

### HCL-SEC-012: Validate input against an allowlist; bind DTOs explicitly
- **Severity:** warn · **Category:** security · **Maps to:** A03:2021, A08:2021, ASVS V5.1.2, V5.1.3
- **Rationale:** Validate type, length, range and format; binding requests straight onto entities lets clients set `isAdmin` (mass assignment).

**Bad**
```ts
await db.user.update({ where: { id }, data: req.body });
```
**Good**
```ts
const { displayName } = UpdateProfile.parse(req.body);  // schema: string, 1-80 chars
await db.user.update({ where: { id }, data: { displayName } });
```

### HCL-SEC-013: Disable XML external entities
- **Severity:** error · **Category:** security · **Maps to:** A05:2021, ASVS V5.5.2
- **Rationale:** DTDs and external entities let XML read local files or reach internal hosts (XXE).

**Bad**
```java
DocumentBuilderFactory dbf = DocumentBuilderFactory.newInstance(); dbf.newDocumentBuilder().parse(input);
```
**Good**
```java
dbf.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
dbf.setXIncludeAware(false); dbf.setExpandEntityReferences(false);
```

### HCL-SEC-014: Set security headers
- **Severity:** warn · **Category:** security · **Maps to:** A05:2021, ASVS V14.4.3–V14.4.7
- **Rationale:** CSP, HSTS, `nosniff` and frame controls blunt XSS, downgrade and clickjacking attacks.

**Bad**
```text
Responses carry no Content-Security-Policy or Strict-Transport-Security header.
```
**Good**
```text
Content-Security-Policy: default-src 'self'; object-src 'none'; frame-ancestors 'none'
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
```

### HCL-SEC-015: Restrict CORS to known origins
- **Severity:** error · **Category:** security · **Maps to:** A05:2021, ASVS V14.5.3
- **Rationale:** Reflecting any `Origin` with credentials lets every site call the API as the user.

**Bad**
```ts
app.use(cors({ origin: true, credentials: true }));
```
**Good**
```ts
app.use(cors({ origin: config.allowedOrigins, credentials: true }));  // explicit list from config
```

### HCL-SEC-016: Return generic errors; never expose stack traces
- **Severity:** warn · **Category:** error-handling · **Maps to:** A05:2021, ASVS V7.4.1, V14.3.2
- **Rationale:** Stack traces and SQL errors reveal versions, schema and paths; log details with a reference ID instead.

**Bad**
```properties
server.error.include-stacktrace=always
```
**Good**
```text
HTTP 500 {"type":"about:blank","title":"Internal error","detail":"Reference a3f9c2"}  (full trace in the server log)
```

### HCL-SEC-017: Pin, lock and scan dependencies
- **Severity:** warn · **Category:** security · **Maps to:** A06:2021, A08:2021, ASVS V14.2.1, V14.2.3
- **Rationale:** Floating versions pull unreviewed code; lockfiles plus a CI scan catch known CVEs.

**Bad**
```jsonc
"dependencies": { "express": "*" }   // and package-lock.json in .gitignore
```
**Good**
```jsonc
"dependencies": { "express": "^5.1.0" }   // lockfile committed; CI runs npm ci and an audit
```

### HCL-SEC-018: Keep secrets in a secret store
- **Severity:** error · **Category:** security · **Maps to:** A07:2021, ASVS V2.10.4, V6.4.1
- **Rationale:** Secrets in code or config files end up in git history, builds and logs.

**Bad**
```yaml
spring.datasource.password: changeme
```
**Good**
```yaml
spring.datasource.password: ${DB_PASSWORD}   # injected from the platform's secret store at runtime
```

### HCL-SEC-019: Harden session cookies
- **Severity:** error · **Category:** security · **Maps to:** A05:2021, A07:2021, ASVS V3.4.1–V3.4.3, V3.2.1
- **Rationale:** Without `Secure`, `HttpOnly` and `SameSite`, cookies leak over HTTP or to scripts; rotate the session ID at login.

**Bad**
```ts
res.cookie("sid", sessionId);
```
**Good**
```ts
res.cookie("__Host-sid", sessionId, { secure: true, httpOnly: true, sameSite: "lax", path: "/" });
```

### HCL-SEC-020: Verify tokens fully
- **Severity:** error · **Category:** security · **Maps to:** A07:2021, ASVS V3.5.3
- **Rationale:** Decoding is not verifying; check signature, allowed algorithms, issuer, audience and expiry.

**Bad**
```ts
const claims = jwt.decode(token);
```
**Good**
```ts
const { payload } = await jwtVerify(token, jwks, { algorithms: ["RS256"], issuer: ISSUER, audience: AUDIENCE });
```

### HCL-SEC-021: Rate-limit authentication and costly endpoints
- **Severity:** warn · **Category:** security · **Maps to:** A07:2021, ASVS V2.2.1, V11.1.4
- **Rationale:** Unlimited attempts enable credential stuffing and resource exhaustion.

**Bad**
```text
POST /login accepts unlimited attempts per account and per IP.
```
**Good**
```text
Per-account and per-IP limits (for example 5 failures in 15 min), then back-off or step-up MFA; 429 on excess.
```

### HCL-SEC-022: Never deserialise untrusted data into objects
- **Severity:** error · **Category:** security · **Maps to:** A08:2021, ASVS V5.5.1, V5.5.3
- **Rationale:** Native serialisation formats can run code during deserialisation; parse plain data formats into DTOs.

**Bad**
```java
Object cmd = new ObjectInputStream(request.getInputStream()).readObject();
```
**Good**
```java
CommandRequest cmd = objectMapper.readValue(request.getInputStream(), CommandRequest.class); // no default typing
```

### HCL-SEC-023: Log security events without sensitive data
- **Severity:** warn · **Category:** logging · **Maps to:** A09:2021, ASVS V7.1.1, V7.2.1, V7.3.1
- **Rationale:** Log logins, access denials and admin actions with who, what and when; never log secrets, and keep input from forging log lines.

**Bad**
```java
log.info("Login " + username + " pwd=" + password);
```
**Good**
```java
log.info("auth.login.failure userId={} ip={} reason={}", userId, clientIp, reason); // JSON encoder escapes CR/LF
```

### HCL-SEC-024: Allowlist server-side outbound requests
- **Severity:** error · **Category:** security · **Maps to:** A10:2021, ASVS V5.2.6, V12.6.1
- **Rationale:** Fetching user-supplied URLs lets attackers reach internal services and cloud metadata (SSRF).

**Bad**
```python
image = requests.get(request.json["avatar_url"], timeout=5).content
```
**Good**
```python
url = urlparse(request.json["avatar_url"])
if url.scheme != "https" or url.hostname not in ALLOWED_IMAGE_HOSTS: raise BadRequestError("avatar host")
```
