> **REPLACE WITH HCL OFFICIAL**: industry-default content until HCL's official guidelines are supplied.

# Python Standards Pack (`python`)

Rules for Python 3.12+ services, libraries and scripts (FastAPI, Django, Flask, data jobs). Apply together with `hcl-general` and `security-owasp`. Tooling defaults: `ruff format` and `ruff check` configured in `pyproject.toml`, mypy or pyright in strict mode, pytest for tests. Ruff rule codes are given in brackets so `check` mode can map linter output to rule IDs.

Cite rules by ID (for example `HCL-PY-005`). **Fix** says whether `fix` mode may apply the rule mechanically (`safe`) or must list it for a human (`manual`).

## Rule index

| ID | Rule | Severity | Category | Fix |
|---|---|---|---|---|
| HCL-PY-001 | Format and lint with ruff | warn | formatting | safe |
| HCL-PY-002 | PEP 8 naming | error | naming | manual |
| HCL-PY-003 | Type-hint public functions and type-check strictly | warn | structure | manual |
| HCL-PY-004 | Use modern typing syntax | info | structure | safe |
| HCL-PY-005 | No mutable default arguments | error | banned-pattern | manual |
| HCL-PY-006 | No bare or blanket `except` | error | error-handling | manual |
| HCL-PY-007 | Chain exceptions with `raise ... from` | warn | error-handling | manual |
| HCL-PY-008 | Manage resources with `with` | error | error-handling | manual |
| HCL-PY-009 | One module logger from `getLogger(__name__)` | warn | logging | manual |
| HCL-PY-010 | Pass log arguments lazily, not as f-strings | warn | logging | safe |
| HCL-PY-011 | Use `logger.exception` in handlers | info | logging | safe |
| HCL-PY-012 | No `print` outside CLI entry points | warn | logging | manual |
| HCL-PY-013 | Use `pathlib` for file paths | info | structure | manual |
| HCL-PY-014 | Datetimes are timezone-aware | warn | banned-pattern | manual |
| HCL-PY-015 | Never run subprocesses through a shell | error | security | manual |
| HCL-PY-016 | No `eval`, `pickle` or unsafe YAML on untrusted data | error | security | manual |
| HCL-PY-017 | Parameterise SQL | error | security | manual |
| HCL-PY-018 | Every HTTP call has a timeout | warn | performance | manual |
| HCL-PY-019 | Don't use `assert` for runtime checks | warn | banned-pattern | manual |
| HCL-PY-020 | Model structured data with dataclasses or Pydantic | info | structure | manual |
| HCL-PY-021 | Mark overrides with `@override` | info | structure | manual |
| HCL-PY-022 | Google-style docstrings on public API | warn | docs | manual |
| HCL-PY-023 | pytest style: plain asserts, fixtures, parametrize | warn | testing | manual |
| HCL-PY-024 | Prefer comprehensions and sets in hot loops | info | performance | manual |

## Rules

### HCL-PY-001: Format and lint with ruff
- **Severity:** warn · **Category:** formatting
- **Rationale:** One fast tool replaces black, isort, flake8 and pyupgrade, configured in one place.

**Bad**
```text
setup.cfg for flake8, .isort.cfg, black in pre-commit, all with different line lengths.
```
**Good**
```toml
[tool.ruff]
target-version = "py312"
line-length = 100
[tool.ruff.lint]
select = ["E", "F", "W", "I", "N", "UP", "B", "S", "BLE", "DTZ", "G", "T20", "PTH", "SIM", "PERF", "TRY", "D"]
pydocstyle.convention = "google"
```

### HCL-PY-002: PEP 8 naming
- **Severity:** error · **Category:** naming
- **Rationale:** `snake_case` functions and variables, `PascalCase` classes, `UPPER_SNAKE` constants, `_leading` for internal [N].

**Bad**
```python
class order_service:
    MaxRetries = 3
    def GetTotal(self, orderId): ...
```
**Good**
```python
class OrderService:
    MAX_RETRIES = 3
    def get_total(self, order_id: int) -> Decimal: ...
```

### HCL-PY-003: Type-hint public functions and type-check strictly
- **Severity:** warn · **Category:** structure
- **Rationale:** Hints document contracts and let mypy or pyright catch `None` and type errors in CI.

**Bad**
```python
def apply_discount(order, pct): ...
```
**Good**
```python
def apply_discount(order: Order, pct: Decimal) -> Order: ...
```

### HCL-PY-004: Use modern typing syntax
- **Severity:** info · **Category:** structure
- **Rationale:** Built-in generics, `X | None` and PEP 695 parameters are shorter and need no imports [UP006, UP007, UP040].

**Bad**
```python
from typing import List, Optional, TypeVar
T = TypeVar("T")
def first(xs: List[T]) -> Optional[T]: ...
```
**Good**
```python
def first[T](xs: list[T]) -> T | None: ...
type OrderIds = list[int]
```

### HCL-PY-005: No mutable default arguments
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** The default is created once and shared by every call [B006].

**Bad**
```python
def add_line(line: Line, lines: list[Line] = []) -> list[Line]: ...
```
**Good**
```python
def add_line(line: Line, lines: list[Line] | None = None) -> list[Line]:
    lines = [] if lines is None else lines
```

### HCL-PY-006: No bare or blanket `except`
- **Severity:** error · **Category:** error-handling
- **Rationale:** Bare `except` also catches `KeyboardInterrupt`; `except Exception: pass` hides bugs [E722, BLE001, S110].

**Bad**
```python
try: charge(card)
except: pass
```
**Good**
```python
try: charge(card)
except PaymentDeclinedError as exc: return Declined(reason=exc.reason)
```

### HCL-PY-007: Chain exceptions with `raise ... from`
- **Severity:** warn · **Category:** error-handling
- **Rationale:** Explicit chaining keeps the original traceback and states intent [B904].

**Bad**
```python
except KeyError: raise ConfigError(f"missing {key}")
```
**Good**
```python
except KeyError as exc: raise ConfigError(f"missing {key}") from exc
```

### HCL-PY-008: Manage resources with `with`
- **Severity:** error · **Category:** error-handling
- **Rationale:** Context managers close files, locks and connections even when an exception is raised [SIM115].

**Bad**
```python
f = open(path); data = f.read(); f.close()
```
**Good**
```python
with open(path, encoding="utf-8") as f: data = f.read()
```

### HCL-PY-009: One module logger from `getLogger(__name__)`
- **Severity:** warn · **Category:** logging
- **Rationale:** Named loggers inherit handler config and show where a line came from; the root logger does not.

**Bad**
```python
logging.info("order saved")
```
**Good**
```python
logger = logging.getLogger(__name__)
logger.info("order saved order_id=%s", order.id)
```

### HCL-PY-010: Pass log arguments lazily, not as f-strings
- **Severity:** warn · **Category:** logging
- **Rationale:** `%s` arguments are only formatted if the level is enabled and stay groupable in log tools [G004].

**Bad**
```python
logger.debug(f"pricing {len(items)} items for {customer_id}")
```
**Good**
```python
logger.debug("pricing %d items for %s", len(items), customer_id)
```

### HCL-PY-011: Use `logger.exception` in handlers
- **Severity:** info · **Category:** logging
- **Rationale:** It logs at ERROR with the traceback attached [TRY400].

**Bad**
```python
except SyncError as exc: logger.error("sync failed: %s", exc)
```
**Good**
```python
except SyncError: logger.exception("sync failed batch=%s", batch_id)
```

### HCL-PY-012: No `print` outside CLI entry points
- **Severity:** warn · **Category:** logging
- **Rationale:** `print` bypasses levels and log shipping; CLIs may print user output from `main()` only [T201].

**Bad**
```python
def save(order: Order) -> None: print("saved", order.id)
```
**Good**
```python
def save(order: Order) -> None: logger.info("saved order_id=%s", order.id)
```

### HCL-PY-013: Use `pathlib` for file paths
- **Severity:** info · **Category:** structure
- **Rationale:** `Path` objects are cross-platform and clearer than string joins [PTH].

**Bad**
```python
cfg = os.path.join(os.path.dirname(__file__), "config", "app.toml")
```
**Good**
```python
cfg = Path(__file__).parent / "config" / "app.toml"
```

### HCL-PY-014: Datetimes are timezone-aware
- **Severity:** warn · **Category:** banned-pattern
- **Rationale:** Naive datetimes compare wrongly across zones and DST; `utcnow()` is deprecated in 3.12 [DTZ005, DTZ003].

**Bad**
```python
expires = datetime.utcnow() + timedelta(hours=1)
```
**Good**
```python
from datetime import UTC, datetime, timedelta
expires = datetime.now(UTC) + timedelta(hours=1)
```

### HCL-PY-015: Never run subprocesses through a shell
- **Severity:** error · **Category:** security
- **Rationale:** `shell=True` with any variable input is command injection [S602, S605].

**Bad**
```python
subprocess.run(f"git log {branch}", shell=True)
```
**Good**
```python
subprocess.run(["git", "log", "--", branch], check=True, timeout=30)
```

### HCL-PY-016: No `eval`, `pickle` or unsafe YAML on untrusted data
- **Severity:** error · **Category:** security
- **Rationale:** Each can execute arbitrary code from the input [S307, S301, S506].

**Bad**
```python
settings = yaml.load(request_body, Loader=yaml.Loader)
```
**Good**
```python
settings = yaml.safe_load(request_body)
```

### HCL-PY-017: Parameterise SQL
- **Severity:** error · **Category:** security
- **Rationale:** String-built SQL is injectable; driver placeholders are not [S608].

**Bad**
```python
cur.execute(f"SELECT * FROM orders WHERE customer = '{customer}'")
```
**Good**
```python
cur.execute("SELECT * FROM orders WHERE customer = %s", (customer,))
```

### HCL-PY-018: Every HTTP call has a timeout
- **Severity:** warn · **Category:** performance
- **Rationale:** `requests` waits forever by default, so one slow dependency hangs the worker [S113].

**Bad**
```python
resp = requests.get(rates_url)
```
**Good**
```python
resp = requests.get(rates_url, timeout=(3.05, 10)); resp.raise_for_status()
```

### HCL-PY-019: Don't use `assert` for runtime checks
- **Severity:** warn · **Category:** banned-pattern
- **Rationale:** Asserts are stripped under `python -O`; use them in tests only [S101].

**Bad**
```python
assert user.is_admin, "forbidden"
```
**Good**
```python
if not user.is_admin: raise PermissionDeniedError(user.id)
```

### HCL-PY-020: Model structured data with dataclasses or Pydantic
- **Severity:** info · **Category:** structure
- **Rationale:** Typed models catch typos and document fields; bare dicts do neither.

**Bad**
```python
order = {"sku": sku, "qty": qty}; total = order["quantity"] * price  # KeyError at runtime
```
**Good**
```python
@dataclass(frozen=True, slots=True)
class OrderLine: sku: str; qty: int
```

### HCL-PY-021: Mark overrides with `@override`
- **Severity:** info · **Category:** structure
- **Rationale:** `typing.override` (3.12) makes the type checker flag overrides whose base method was renamed.

**Bad**
```python
class CsvExporter(Exporter):
    def export(self, rows: list[Row]) -> bytes: ...
```
**Good**
```python
class CsvExporter(Exporter):
    @override
    def export(self, rows: list[Row]) -> bytes: ...
```

### HCL-PY-022: Google-style docstrings on public API
- **Severity:** warn · **Category:** docs
- **Rationale:** Consistent docstrings render in IDEs and doc tools and state what is raised [D].

**Bad**
```python
def convert(amount, currency):  # converts
    ...
```
**Good**
```python
def convert(amount: Money, currency: str) -> Money:
    """Convert an amount at today's rate.

    Raises:
        UnknownCurrencyError: If the ISO 4217 code is not supported.
    """
```

### HCL-PY-023: pytest style: plain asserts, fixtures, parametrize
- **Severity:** warn · **Category:** testing
- **Rationale:** pytest rewrites plain asserts into clear diffs; parametrize covers boundaries without copy-paste.

**Bad**
```python
class TestPrice(unittest.TestCase):
    def test1(self): self.assertTrue(price(100) == 90)
```
**Good**
```python
@pytest.mark.parametrize(("subtotal", "expected"), [(99, 99), (100, 90)])
def test_price_applies_discount_from_threshold(subtotal: int, expected: int) -> None:
    assert price(subtotal) == expected
```

### HCL-PY-024: Prefer comprehensions and sets in hot loops
- **Severity:** info · **Category:** performance
- **Rationale:** Comprehensions avoid repeated `append` lookups; `x in list` inside a loop is quadratic [PERF401].

**Bad**
```python
result = []
for o in orders:
    if o.customer_id in vip_ids_list: result.append(o)
```
**Good**
```python
vip_ids = set(vip_ids_list)
result = [o for o in orders if o.customer_id in vip_ids]
```
