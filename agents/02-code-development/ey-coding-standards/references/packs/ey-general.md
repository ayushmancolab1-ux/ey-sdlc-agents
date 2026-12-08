> **REPLACE WITH EY OFFICIAL**: industry-default content until EY's official guidelines are supplied.

# EY General Standards Pack (`ey-general`)

Language-neutral rules that apply to every repository, whatever the stack. Language packs (`java-spring`, `dotnet`, `javascript-typescript`, `python`, `salesforce-apex-lwc`) add stack-specific rules, and `security-owasp` adds security rules. When a language pack and this pack disagree, the language pack wins. Project rules in `.ey-agents/standards/` win over both.

Cite rules by ID (for example `EY-GEN-014`). **Fix** says whether `fix` mode may apply the rule mechanically (`safe`) or must list it for a human (`manual`).

## Rule index

| ID | Rule | Severity | Category | Fix |
|---|---|---|---|---|
| EY-GEN-001 | Format with the project's configured formatter | warn | formatting | safe |
| EY-GEN-002 | Names reveal intent | warn | naming | manual |
| EY-GEN-003 | Follow the language's casing convention | error | naming | manual |
| EY-GEN-004 | Booleans read as predicates | info | naming | manual |
| EY-GEN-005 | No magic numbers or strings | warn | structure | manual |
| EY-GEN-006 | Keep functions short and single-purpose | warn | structure | manual |
| EY-GEN-007 | Limit nesting; use guard clauses | warn | structure | manual |
| EY-GEN-008 | No boolean flag parameters | info | structure | manual |
| EY-GEN-009 | Remove unused imports, variables and private members | warn | structure | safe |
| EY-GEN-010 | Document every public API | warn | docs | manual |
| EY-GEN-011 | Comments explain why, not what | info | docs | manual |
| EY-GEN-012 | No commented-out code | warn | docs | safe |
| EY-GEN-013 | TODO and FIXME carry a ticket ID | info | docs | manual |
| EY-GEN-014 | Never swallow exceptions | error | error-handling | manual |
| EY-GEN-015 | Catch the narrowest exception type | warn | error-handling | manual |
| EY-GEN-016 | Preserve the cause when wrapping errors | warn | error-handling | manual |
| EY-GEN-017 | Validate input at trust boundaries and fail fast | warn | error-handling | manual |
| EY-GEN-018 | Use the project logger, never print to stdout | warn | logging | manual |
| EY-GEN-019 | Never log secrets or personal data | error | logging | manual |
| EY-GEN-020 | No hardcoded secrets, hosts or environment config | error | banned-pattern | manual |
| EY-GEN-021 | New logic ships with tests | warn | testing | manual |
| EY-GEN-022 | Tests are deterministic | warn | testing | manual |
| EY-GEN-023 | No I/O or queries inside loops | warn | performance | manual |

## Rules

### EY-GEN-001: Format with the project's configured formatter
- **Severity:** warn · **Category:** formatting
- **Rationale:** Machine formatting ends style debates and keeps diffs limited to real changes.

**Bad**
```text
Hand-formatted files with mixed tabs/spaces; formatter config missing or ignored in CI.
```
**Good**
```text
Formatter config committed (.editorconfig + prettier / ruff format / dotnet format / spotless) and checked in CI.
```

### EY-GEN-002: Names reveal intent
- **Severity:** warn · **Category:** naming
- **Rationale:** Readers should understand what a value holds without reading its assignment.

**Bad**
```java
int d; List<Order> list2; void proc(Data x) { }
```
**Good**
```java
int daysUntilExpiry; List<Order> overdueOrders; void settleInvoice(Invoice invoice) { }
```

### EY-GEN-003: Follow the language's casing convention
- **Severity:** error · **Category:** naming
- **Rationale:** Mixed casing makes symbol kinds unreadable at a glance and breaks linters.

**Bad**
```python
class order_service: ...
def GetTotal(): ...
```
**Good**
```python
class OrderService: ...
def get_total(): ...
```

### EY-GEN-004: Booleans read as predicates
- **Severity:** info · **Category:** naming
- **Rationale:** `is`/`has`/`can` prefixes make conditions read like sentences.

**Bad**
```ts
const active = user.status === "ACTIVE";
```
**Good**
```ts
const isActive = user.status === "ACTIVE";
```

### EY-GEN-005: No magic numbers or strings
- **Severity:** warn · **Category:** structure
- **Rationale:** Named constants document meaning and keep a value in one place.

**Bad**
```java
if (attempts > 3) lock(account);
```
**Good**
```java
private static final int MAX_LOGIN_ATTEMPTS = 3;
if (attempts > MAX_LOGIN_ATTEMPTS) lock(account);
```

### EY-GEN-006: Keep functions short and single-purpose
- **Severity:** warn · **Category:** structure
- **Rationale:** Functions over ~60 lines or cyclomatic complexity over 10 are hard to test and review.

**Bad**
```text
processOrder(): validates, prices, saves, emails and audits in 180 lines.
```
**Good**
```text
processOrder() calls validate(), price(), save(), notify(), each one job and under 30 lines.
```

### EY-GEN-007: Limit nesting; use guard clauses
- **Severity:** warn · **Category:** structure
- **Rationale:** More than three levels of nesting hides the main path; early returns flatten it.

**Bad**
```ts
if (order) { if (order.items.length) { if (isPaid(order)) { ship(order); } } }
```
**Good**
```ts
if (!order || order.items.length === 0 || !isPaid(order)) return;
ship(order);
```

### EY-GEN-008: No boolean flag parameters
- **Severity:** info · **Category:** structure
- **Rationale:** `render(true)` hides meaning at the call site and signals two functions in one.

**Bad**
```java
report.export(true);
```
**Good**
```java
report.exportAsPdf();
```

### EY-GEN-009: Remove unused imports, variables and private members
- **Severity:** warn · **Category:** structure
- **Rationale:** Dead declarations mislead readers and slow builds; removal is behaviour-preserving.

**Bad**
```python
import os  # never used
```
**Good**
```python
# import removed (ruff F401 / IDE "optimise imports")
```

### EY-GEN-010: Document every public API
- **Severity:** warn · **Category:** docs
- **Rationale:** Callers need contract, parameters, return value and failure modes without reading the body.

**Bad**
```java
public Money convert(Money amount, String currency) { ... }
```
**Good**
```java
/** Converts {@code amount} to {@code currency} at today's rate.
 *  @throws UnknownCurrencyException if the ISO 4217 code is not supported */
public Money convert(Money amount, String currency) { ... }
```

### EY-GEN-011: Comments explain why, not what
- **Severity:** info · **Category:** docs
- **Rationale:** Code shows what happens; only a comment can record the reason or constraint.

**Bad**
```ts
i++; // increment i
```
**Good**
```ts
retries++; // gateway returns 503 during nightly batch; retry rather than fail the checkout
```

### EY-GEN-012: No commented-out code
- **Severity:** warn · **Category:** docs
- **Rationale:** Version control keeps history; dead code in comments rots and confuses.

**Bad**
```java
// legacyTax = calcOldTax(order);
```
**Good**
```java
// (line deleted; recover from git history if needed)
```

### EY-GEN-013: TODO and FIXME carry a ticket ID
- **Severity:** info · **Category:** docs
- **Rationale:** Untracked TODOs never get done; a ticket makes the debt visible and owned.

**Bad**
```python
# TODO fix this later
```
**Good**
```python
# TODO(PAY-412): replace polling with webhook once the provider supports it
```

### EY-GEN-014: Never swallow exceptions
- **Severity:** error · **Category:** error-handling
- **Rationale:** An empty catch turns a failure into silent data corruption.

**Bad**
```java
try { ledger.post(entry); } catch (Exception e) { }
```
**Good**
```java
try { ledger.post(entry); }
catch (LedgerException e) { log.error("Posting failed for entry {}", entry.id(), e); throw e; }
```

### EY-GEN-015: Catch the narrowest exception type
- **Severity:** warn · **Category:** error-handling
- **Rationale:** Catching the base type also catches programming errors you meant to see.

**Bad**
```python
try: rate = fetch_rate(code)
except Exception: rate = DEFAULT_RATE
```
**Good**
```python
try: rate = fetch_rate(code)
except RateUnavailableError: rate = DEFAULT_RATE
```

### EY-GEN-016: Preserve the cause when wrapping errors
- **Severity:** warn · **Category:** error-handling
- **Rationale:** A wrapped error without its cause loses the stack trace needed for diagnosis.

**Bad**
```java
catch (SQLException e) { throw new RepositoryException("save failed"); }
```
**Good**
```java
catch (SQLException e) { throw new RepositoryException("save failed", e); }
```

### EY-GEN-017: Validate input at trust boundaries and fail fast
- **Severity:** warn · **Category:** error-handling
- **Rationale:** Rejecting bad input at the edge keeps invalid state out of the domain.

**Bad**
```ts
function setQuantity(q: number) { this.quantity = q; }
```
**Good**
```ts
function setQuantity(q: number) {
  if (!Number.isInteger(q) || q < 1) throw new RangeError(`quantity must be >= 1, got ${q}`);
  this.quantity = q;
}
```

### EY-GEN-018: Use the project logger, never print to stdout
- **Severity:** warn · **Category:** logging
- **Rationale:** Print statements bypass levels, correlation IDs and log shipping.

**Bad**
```java
System.out.println("Order saved " + id);
```
**Good**
```java
log.info("Order saved orderId={}", id);
```

### EY-GEN-019: Never log secrets or personal data
- **Severity:** error · **Category:** logging
- **Rationale:** Logs are widely readable and long-lived; leaked credentials or PII are a reportable incident.

**Bad**
```python
logger.info("login user=%s password=%s card=%s", email, password, card_number)
```
**Good**
```python
logger.info("login user_id=%s", user.id)
```

### EY-GEN-020: No hardcoded secrets, hosts or environment config
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** Config in code leaks secrets and forces a rebuild per environment.

**Bad**
```ts
const db = connect("db-prod.internal:5432", "app", "changeme");
```
**Good**
```ts
const db = connect(config.db.host, config.db.user, await secrets.get("db-password"));
```

### EY-GEN-021: New logic ships with tests
- **Severity:** warn · **Category:** testing
- **Rationale:** Untested branches are where regressions land; tests document intended behaviour.

**Bad**
```text
PR adds discount rules and changes no test files.
```
**Good**
```text
PR adds discount rules plus tests for each rule, the boundary values and the invalid-input path.
```

### EY-GEN-022: Tests are deterministic
- **Severity:** warn · **Category:** testing
- **Rationale:** Sleeps, wall clocks, random data and live network calls make tests flaky.

**Bad**
```python
time.sleep(2); assert job.done
```
**Good**
```python
clock.advance(seconds=2); assert job.done  # injected fake clock
```

### EY-GEN-023: No I/O or queries inside loops
- **Severity:** warn · **Category:** performance
- **Rationale:** Per-item calls multiply latency (N+1); batch them.

**Bad**
```java
for (Long id : ids) customers.add(repo.findById(id).orElseThrow());
```
**Good**
```java
List<Customer> customers = repo.findAllById(ids);
```
