> **REPLACE WITH HCL OFFICIAL**: industry-default content until HCL's official guidelines are supplied.

# JavaScript and TypeScript Standards Pack (`javascript-typescript`)

Rules for TypeScript 5.x and modern JavaScript (ES2022+) on Node.js and in the browser, including React and Angular front ends. Apply together with `hcl-general` and `security-owasp`. Tooling defaults: ESLint 9 flat config (`eslint.config.js`) with `typescript-eslint` type-checked presets, Prettier for formatting, Vitest or Jest with Testing Library for tests.

Cite rules by ID (for example `HCL-JS-011`). **Fix** says whether `fix` mode may apply the rule mechanically (`safe`) or must list it for a human (`manual`).

## Rule index

| ID | Rule | Severity | Category | Fix |
|---|---|---|---|---|
| HCL-JS-001 | Enable `strict` in `tsconfig.json` | error | structure | manual |
| HCL-JS-002 | Format with Prettier | warn | formatting | safe |
| HCL-JS-003 | Lint with ESLint flat config and typescript-eslint | warn | structure | manual |
| HCL-JS-004 | Naming conventions | error | naming | manual |
| HCL-JS-005 | No `any`; use `unknown` and narrow | error | banned-pattern | manual |
| HCL-JS-006 | No non-null assertions | warn | banned-pattern | manual |
| HCL-JS-007 | `const` by default, never `var` | warn | banned-pattern | safe |
| HCL-JS-008 | Use strict equality | error | banned-pattern | manual |
| HCL-JS-009 | Use `import type` for type-only imports | info | structure | safe |
| HCL-JS-010 | Prefer named exports | info | structure | manual |
| HCL-JS-011 | No floating promises | error | error-handling | manual |
| HCL-JS-012 | Throw `Error` objects and keep the `cause` | warn | error-handling | manual |
| HCL-JS-013 | Use `??` for defaults, not logical OR | warn | error-handling | manual |
| HCL-JS-014 | Validate external data at runtime | warn | error-handling | manual |
| HCL-JS-015 | Exhaustive discriminated unions | warn | structure | manual |
| HCL-JS-016 | Prefer union types or `as const` over `enum` | info | structure | manual |
| HCL-JS-017 | Use `satisfies` for typed literals | info | structure | manual |
| HCL-JS-018 | No `console` in application code | warn | logging | manual |
| HCL-JS-019 | `@ts-expect-error` with a reason, never `@ts-ignore` | warn | banned-pattern | manual |
| HCL-JS-020 | No `eval` or raw HTML injection | error | security | manual |
| HCL-JS-021 | Follow the Rules of Hooks | error | structure | manual |
| HCL-JS-022 | Run independent awaits concurrently | warn | performance | manual |
| HCL-JS-023 | Query the DOM by role in component tests | warn | testing | manual |
| HCL-JS-024 | No focused or silently skipped tests | error | testing | manual |
| HCL-JS-025 | TSDoc on exported functions and types | info | docs | manual |

## Rules

### HCL-JS-001: Enable `strict` in `tsconfig.json`
- **Severity:** error · **Category:** structure
- **Rationale:** Strict mode turns on null checks and `noImplicitAny`, catching most type bugs at compile time.

**Bad**
```json
{ "compilerOptions": { "strict": false } }
```
**Good**
```json
{ "compilerOptions": { "strict": true, "noUncheckedIndexedAccess": true, "verbatimModuleSyntax": true } }
```

### HCL-JS-002: Format with Prettier
- **Severity:** warn · **Category:** formatting
- **Rationale:** One formatter, run in CI, ends style review comments; keep ESLint for logic rules only.

**Bad**
```text
eslint-plugin-prettier rules and stylistic ESLint rules fighting each other.
```
**Good**
```text
.prettierrc committed; CI runs `prettier --check .`; eslint-config-prettier disables conflicting rules.
```

### HCL-JS-003: Lint with ESLint flat config and typescript-eslint
- **Severity:** warn · **Category:** structure
- **Rationale:** `.eslintrc` is removed in ESLint 9; type-checked presets catch async and `any` misuse.

**Bad**
```text
.eslintrc.json with "extends": ["eslint:recommended"]
```
**Good**
```js
// eslint.config.js
import js from "@eslint/js"; import { defineConfig } from "eslint/config"; import tseslint from "typescript-eslint";
export default defineConfig(js.configs.recommended, tseslint.configs.strictTypeChecked,
  { languageOptions: { parserOptions: { projectService: true } } });
```

### HCL-JS-004: Naming conventions
- **Severity:** error · **Category:** naming
- **Rationale:** camelCase values and functions, PascalCase types, classes and components, UPPER_SNAKE module constants, kebab-case file names.

**Bad**
```ts
type order_line = {}; const Max_retries = 3; function Get_Total() {}  // file: OrderUtils.ts
```
**Good**
```ts
type OrderLine = {}; const MAX_RETRIES = 3; function getTotal() {}     // file: order-utils.ts
```

### HCL-JS-005: No `any`; use `unknown` and narrow
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** `any` switches off type checking for everything it touches.

**Bad**
```ts
function parse(body: any) { return body.items.length; }
```
**Good**
```ts
function parse(body: unknown) { return OrderSchema.parse(body).items.length; }
```

### HCL-JS-006: No non-null assertions
- **Severity:** warn · **Category:** banned-pattern
- **Rationale:** `!` tells the compiler to trust you; handle the missing case instead.

**Bad**
```ts
const user = users.find((u) => u.id === id)!;
```
**Good**
```ts
const user = users.find((u) => u.id === id);
if (!user) throw new NotFoundError(`user ${id}`);
```

### HCL-JS-007: `const` by default, never `var`
- **Severity:** warn · **Category:** banned-pattern
- **Rationale:** `var` is function-scoped and hoisted; `const` signals no reassignment (`prefer-const`, `no-var`).

**Bad**
```js
var total = 0; let rate = 0.2;
```
**Good**
```js
let total = 0; const rate = 0.2;
```

### HCL-JS-008: Use strict equality
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** `==` coerces types (`"0" == 0` is true); `eqeqeq` allows only `== null` if configured.

**Bad**
```ts
if (status == 1) { ... }
```
**Good**
```ts
if (status === 1) { ... }
```

### HCL-JS-009: Use `import type` for type-only imports
- **Severity:** info · **Category:** structure
- **Rationale:** Type imports are erased predictably under `verbatimModuleSyntax` and avoid runtime cycles.

**Bad**
```ts
import { Order, OrderStatus } from "./order";  // Order is only a type
```
**Good**
```ts
import { type Order, OrderStatus } from "./order";
```

### HCL-JS-010: Prefer named exports
- **Severity:** info · **Category:** structure
- **Rationale:** Named exports keep names consistent across imports and refactor safely. Framework entry files (pages, routes) are exempt.

**Bad**
```ts
export default function (o: Order) { ... }
```
**Good**
```ts
export function calculateTax(o: Order) { ... }
```

### HCL-JS-011: No floating promises
- **Severity:** error · **Category:** error-handling
- **Rationale:** An un-awaited promise loses its rejection and races the code after it.

**Bad**
```ts
saveOrder(order); res.status(201).end();
```
**Good**
```ts
await saveOrder(order); res.status(201).end();
// fire-and-forget only on purpose: void audit(order).catch(logError);
```

### HCL-JS-012: Throw `Error` objects and keep the `cause`
- **Severity:** warn · **Category:** error-handling
- **Rationale:** Strings have no stack; `cause` keeps the original error; caught values are `unknown`.

**Bad**
```ts
catch (e) { throw "payment failed: " + e; }
```
**Good**
```ts
catch (e: unknown) { throw new PaymentError("payment failed", { cause: e }); }
```

### HCL-JS-013: Use `??` for defaults, not logical OR
- **Severity:** warn · **Category:** error-handling
- **Rationale:** `||` replaces valid falsy values such as `0` and `""`.

**Bad**
```ts
const pageSize = query.pageSize || 20;  // pageSize 0 becomes 20
```
**Good**
```ts
const pageSize = query.pageSize ?? 20;
```

### HCL-JS-014: Validate external data at runtime
- **Severity:** warn · **Category:** error-handling
- **Rationale:** Types vanish at runtime; API, form and storage data must be parsed, not cast.

**Bad**
```ts
const order = (await res.json()) as Order;
```
**Good**
```ts
const order = OrderSchema.parse(await res.json());  // zod or valibot schema
```

### HCL-JS-015: Exhaustive discriminated unions
- **Severity:** warn · **Category:** structure
- **Rationale:** A `never` check makes the compiler flag every switch when a new variant is added.

**Bad**
```ts
switch (event.type) { case "paid": ...; case "refunded": ...; }
```
**Good**
```ts
switch (event.type) {
  case "paid": return onPaid(event); case "refunded": return onRefund(event);
  default: { const unhandled: never = event; throw new Error(`unhandled ${JSON.stringify(unhandled)}`); }
}
```

### HCL-JS-016: Prefer union types or `as const` over `enum`
- **Severity:** info · **Category:** structure
- **Rationale:** Unions are erased at runtime and work with `erasableSyntaxOnly` and type-stripping runtimes.

**Bad**
```ts
enum Status { Open = "OPEN", Closed = "CLOSED" }
```
**Good**
```ts
export const STATUS = { open: "OPEN", closed: "CLOSED" } as const;
export type Status = (typeof STATUS)[keyof typeof STATUS];
```

### HCL-JS-017: Use `satisfies` for typed literals
- **Severity:** info · **Category:** structure
- **Rationale:** `satisfies` checks the shape while keeping the literal's narrow type; a type annotation widens it.

**Bad**
```ts
const routes: Record<string, string> = { home: "/", orders: "/orders" };
```
**Good**
```ts
const routes = { home: "/", orders: "/orders" } satisfies Record<string, string>;
```

### HCL-JS-018: No `console` in application code
- **Severity:** warn · **Category:** logging
- **Rationale:** Use the project logger (for example pino) for levels and structured fields (`no-console`).

**Bad**
```ts
console.log("order created", order);
```
**Good**
```ts
logger.info({ orderId: order.id }, "order created");
```

### HCL-JS-019: `@ts-expect-error` with a reason, never `@ts-ignore`
- **Severity:** warn · **Category:** banned-pattern
- **Rationale:** `@ts-expect-error` fails once the error is fixed, so suppressions don't outlive their need.

**Bad**
```ts
// @ts-ignore
chart.legacyApi(opts);
```
**Good**
```ts
// @ts-expect-error -- chart v3 typings omit legacyApi; remove after upgrade (UI-231)
chart.legacyApi(opts);
```

### HCL-JS-020: No `eval` or raw HTML injection
- **Severity:** error · **Category:** security
- **Rationale:** `eval`, `new Function`, `innerHTML` and `dangerouslySetInnerHTML` with untrusted data enable XSS.

**Bad**
```tsx
<div dangerouslySetInnerHTML={{ __html: comment.body }} />
```
**Good**
```tsx
<div>{comment.body}</div>  // or DOMPurify.sanitize() when rich text is required
```

### HCL-JS-021: Follow the Rules of Hooks
- **Severity:** error · **Category:** structure
- **Rationale:** Hooks called conditionally or with missing dependencies cause stale state (`eslint-plugin-react-hooks`).

**Bad**
```tsx
if (id) { useEffect(() => { load(id); }, []); }
```
**Good**
```tsx
useEffect(() => { if (id) load(id); }, [id]);
```

### HCL-JS-022: Run independent awaits concurrently
- **Severity:** warn · **Category:** performance
- **Rationale:** Sequential awaits on unrelated calls add their latencies together.

**Bad**
```ts
const user = await getUser(id); const orders = await getOrders(id);
```
**Good**
```ts
const [user, orders] = await Promise.all([getUser(id), getOrders(id)]);
```

### HCL-JS-023: Query the DOM by role in component tests
- **Severity:** warn · **Category:** testing
- **Rationale:** Role and label queries test what users and assistive tech see, not implementation details.

**Bad**
```tsx
expect(container.querySelector(".btn-primary")).toBeTruthy();
```
**Good**
```tsx
expect(screen.getByRole("button", { name: /place order/i })).toBeEnabled();
```

### HCL-JS-024: No focused or silently skipped tests
- **Severity:** error · **Category:** testing
- **Rationale:** A committed `.only` silently disables the rest of the suite; skips need a ticket.

**Bad**
```ts
it.only("applies discount", ...); it.skip("refund flow", ...);
```
**Good**
```ts
it("applies discount", ...); it.skip("refund flow: blocked by PAY-77", ...);
```

### HCL-JS-025: TSDoc on exported functions and types
- **Severity:** info · **Category:** docs
- **Rationale:** Editors show TSDoc on hover; document contract and thrown errors.

**Bad**
```ts
export function convert(amount: Money, currency: string): Money { ... }
```
**Good**
```ts
/** Converts `amount` to `currency` at today's rate. @throws UnknownCurrencyError for unsupported ISO 4217 codes. */
export function convert(amount: Money, currency: string): Money { ... }
```
