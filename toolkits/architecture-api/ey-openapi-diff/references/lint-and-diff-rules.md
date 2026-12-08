# OpenAPI lint and diff rules

This page mirrors `LINT_RULES` and `DIFF_RULES` in `scripts/openapi_diff.py`. The script is the source of truth, and a test checks that the two match.

## Lint rules (`lint SPEC`)

| Rule | Checks | Severity | Fix |
|---|---|---|---|
| EY-OAS-001 | Operation has no `operationId` | medium | Add a unique camelCase `operationId`. Code generators and SDKs name methods after it |
| EY-OAS-002 | Operation has neither `summary` nor `description` | low | Add a one-line `summary` that says what the operation does |
| EY-OAS-003 | A 2xx response declares a JSON media type without a `schema`, or a GET 2xx response has no body at all (204 is exempt) | medium | Describe the body with a schema, ideally a `$ref` to `components/schemas` |
| EY-OAS-004 | No security schemes (`components.securitySchemes`, or `securityDefinitions` in Swagger 2.0) | medium | Define the schemes and apply them with a global `security` requirement |
| EY-OAS-005 | A literal path segment is not lowercase kebab-case (has capitals or underscores, e.g. `/stockItems`, `/stock_levels`) | low | Use `/stock-items` style throughout. Path parameters (`{itemId}`) are not checked |
| EY-OAS-006 | The same `operationId` is used by more than one operation | high | Make every `operationId` unique. Duplicates break generated clients |
| EY-OAS-007 | Operation documents no 4xx response (`4XX` counts) | low | Document at least the client errors callers must handle (400, 401, 404, 409, 422) |
| EY-OAS-008 | A local `$ref` (`#/...`) points to nothing | medium | Fix the pointer or add the missing component |

Line numbers point at the path key in the spec (or at `components` / the broken `$ref` for document-level rules). They are a navigation aid, not an exact location.

## Diff rules (`diff OLD NEW`)

Every breaking change is **high** severity, so `--fail-on breaking` (an alias for `--fail-on high`) gates on any of them. Non-breaking changes are **info**. Each finding also carries `change` (`breaking` or `non-breaking`) and `operation` (`GET /orders/{id}`).

| Rule | Change | Severity | Kind |
|---|---|---|---|
| EY-OAS-101 | Path removed | high | breaking |
| EY-OAS-102 | Operation (HTTP method) removed from a path that still exists | high | breaking |
| EY-OAS-103 | New required parameter, or an optional parameter became required | high | breaking |
| EY-OAS-104 | Parameter type changed | high | breaking |
| EY-OAS-105 | Response code removed | high | breaking |
| EY-OAS-106 | Property removed from a response schema | high | breaking |
| EY-OAS-107 | Property type changed (request or response, nested properties and array items included) | high | breaking |
| EY-OAS-108 | Request body field newly required, or the request body itself became required | high | breaking |
| EY-OAS-109 | Enum value removed (parameter or schema property) | high | breaking |
| EY-OAS-120 | Path added | info | non-breaking |
| EY-OAS-121 | Operation (HTTP method) added to an existing path | info | non-breaking |
| EY-OAS-122 | Optional parameter added | info | non-breaking |

A removed path is reported once (EY-OAS-101), not once per method. Findings for removed paths and methods point at the OLD file; all others point at the NEW file.

## How specs are read
- **JSON** is parsed natively. **YAML** (`.yaml`, `.yml`, or any file that does not start with `{`) needs PyYAML. Without it the script exits 2 and asks for JSON. Convert with any YAML-to-JSON tool, or `pip install pyyaml`.
- **Local `$ref`s** (`#/components/...`, with `~0`/`~1` escapes) are inlined before linting and diffing. A recursive schema (a `Category` with a `parent: Category`) is inlined once, and the inner reference is left as `{"$ref": ...}`. External refs (`other.yaml#/X`, URLs) are left as they are and are not compared.
- **Path-level `parameters`** are merged into each operation. The operation's own parameter wins when both define the same `in` and `name`.
- **Swagger 2.0** is best-effort: `securityDefinitions`, parameter-level `type`, and response-level `schema` are understood; `in: body` parameters are not compared.

## What the diff does not catch
- Changes inside `allOf`, `oneOf` and `anyOf` compositions, and `additionalProperties`.
- Renamed paths. A rename shows up as a removed path plus an added path. Check the pair by hand.
- Semantic changes such as different validation (`minLength`, `pattern`, `format`), defaults or behaviour. Review these by hand.
- Security requirement changes. A new scope or scheme can break clients, so review `security` diffs by hand.

## Triage guide
| Situation | Action |
|---|---|
| Breaking change that was intended | Bump the major version (or add a `/v2` path), keep the old version during a deprecation window, and tell consumers |
| Breaking change that was not intended | Restore the old contract: re-add the field or code, or make the new parameter optional with a default |
| Only non-breaking changes | Note them in the changelog. A minor version bump is enough |
| Lint findings on a new spec | Fix EY-OAS-006 and EY-OAS-008 first, because they break code generation; then the medium-severity rules |
