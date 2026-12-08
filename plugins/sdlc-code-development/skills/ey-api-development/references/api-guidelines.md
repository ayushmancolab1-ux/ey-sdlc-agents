# API guidelines

Defaults for REST APIs (and notes for GraphQL). Project rules and an existing, consistent API style take precedence. Where an existing style is unsafe or contradicts HTTP semantics, follow this file for new operations and flag the old ones.

## 1. Resource naming
- Nouns, plural, lowercase, kebab-case: `/customers`, `/credit-limits`, `/customers/{customerId}/orders`.
- No verbs in paths for CRUD. Use the HTTP method. For genuine actions that aren't CRUD, use a sub-resource noun (`POST /orders/{id}/cancellation`) or, sparingly, a colon action (`POST /orders/{id}:cancel`). Pick one style per API.
- Nest at most two levels. Beyond that, use top-level resources with filters (`/orders?customerId=...`).
- IDs are opaque strings (UUIDs or ULIDs) in public APIs, not database sequence numbers.
- JSON property names use `camelCase` (or the existing API's convention, consistently). Query parameters use the same case as properties.
- Dates and times are RFC 3339 strings in UTC (`2026-03-01T09:30:00Z`); dates without time are `YYYY-MM-DD`. Money is `{ "amount": "125.50", "currency": "EUR" }` with the amount as a string or integer minor units, never a float.
- Enums are documented and stable; adding a value can break strict clients, so treat it as a potentially breaking change and say so.

## 2. HTTP methods
| Method | Use | Safe | Idempotent | Typical success |
|---|---|---|---|---|
| GET | Read a resource or collection | yes | yes | 200 |
| POST | Create in a collection, or trigger an action | no | no (use `Idempotency-Key`) | 201 + `Location`, or 202 |
| PUT | Replace a resource completely | no | yes | 200 or 204 |
| PATCH | Partial update (`application/merge-patch+json`) | no | not guaranteed | 200 or 204 |
| DELETE | Remove a resource | no | yes | 204 (also 204 if already gone, or 404, chosen consistently) |

## 3. Versioning
- Version in the path for public and partner APIs: `/v1/customers`. Header or media-type versioning is acceptable if the platform already uses it.
- Only major versions appear in the path. Minor, backward-compatible changes ship without a new version.
- **Non-breaking:** adding an optional request field, a new response field, a new operation, a new optional query parameter.
- **Breaking:** removing or renaming a field, path or operation; changing a type or format; making an optional field required; adding a required parameter; removing an enum value; changing status codes or error shapes; tightening validation.
- Run a breaking-change diff on every contract change (the `ey-openapi-diff` toolkit does this).
- Deprecate before removal: mark `deprecated: true` in the spec, send `Deprecation` and `Sunset` headers, and publish the timeline. Keep the old version for at least one agreed deprecation window.

## 4. Status codes
| Code | When |
|---|---|
| 200 OK | Successful read or update with a body |
| 201 Created | Resource created; include `Location` and usually the resource |
| 202 Accepted | Async processing started; return a status resource URL |
| 204 No Content | Success with no body (DELETE, some PUT/PATCH) |
| 400 Bad Request | Malformed syntax or invalid parameters |
| 401 Unauthorized | Missing or invalid authentication; include `WWW-Authenticate` |
| 403 Forbidden | Authenticated but not allowed |
| 404 Not Found | Resource doesn't exist, or the caller mustn't know it exists |
| 405 Method Not Allowed | Method not supported on the resource |
| 409 Conflict | State conflict: duplicate, version mismatch, idempotency key reused with a different body |
| 412 Precondition Failed | `If-Match` ETag didn't match (optimistic locking) |
| 415 Unsupported Media Type | Wrong `Content-Type` |
| 422 Unprocessable Content | Well-formed request that fails business validation |
| 429 Too Many Requests | Rate limited; include `Retry-After` |
| 500 Internal Server Error | Unexpected failure; no internal details in the body |
| 502 / 503 / 504 | Upstream failure, temporarily unavailable (with `Retry-After`), upstream timeout |

Never return 200 with an error in the body.

## 5. Error envelope: RFC 9457 problem details
All error responses use `Content-Type: application/problem+json` (RFC 9457, which replaces RFC 7807).

```json
{
  "type": "urn:problem-type:validation-failed",
  "title": "Request validation failed",
  "status": 422,
  "detail": "2 fields are invalid.",
  "instance": "/v1/customers/7f3c2a/credit-limits",
  "traceId": "0123456789abcdef0123456789abcdef",
  "errors": [
    { "pointer": "/amount", "code": "must_be_positive", "detail": "Amount must be greater than 0." },
    { "pointer": "/currency", "code": "unsupported", "detail": "Currency XYZ is not supported." }
  ]
}
```
- `type` is a stable URI identifying the problem kind (a URN as here, or a URL on your own documentation domain that explains the problem; `about:blank` when there is nothing more specific). Clients switch on `type` (or `code`), never on `title` or `detail` text.
- `title` is a short, fixed summary per `type`; `detail` is specific to this occurrence and safe to show.
- `status` matches the HTTP status.
- Extensions used here: `traceId` (correlation with logs) and `errors[]` for field-level validation with a JSON Pointer (RFC 6901) to the offending field.
- Never include stack traces, exception class names, SQL, hostnames or other users' data.
- Map exceptions to problems in **one** place (Spring `@RestControllerAdvice` with `ProblemDetail`, ASP.NET Core `AddProblemDetails()` + `IExceptionHandler`, a NestJS exception filter, a FastAPI exception handler, an Apex REST helper that sets `RestContext.response`).

## 6. Pagination, filtering and sorting
- Every collection endpoint is paginated, with a default page size (for example 20) and a maximum (for example 100). Requests over the maximum are clamped or rejected with 400, consistently.
- **Cursor pagination** (preferred for large or changing data):
  `GET /v1/orders?limit=20&cursor=eyJpZCI6...` returns
  `{ "data": [...], "page": { "nextCursor": "...", "limit": 20 } }`. Cursors are opaque, and `nextCursor` is absent on the last page.
- **Offset pagination** (acceptable for small, stable admin lists): `?page=2&pageSize=20` returning `page`, `pageSize`, and `totalItems` only if counting is cheap.
- Optionally add RFC 8288 `Link` headers (`rel="next"`) alongside the body.
- Filtering: simple query parameters named after fields (`?status=OPEN&customerId=...`); ranges with suffixes (`createdFrom`, `createdTo`).
- Sorting: `?sort=createdAt,-amount` (prefix `-` for descending). Only allow sorting on indexed fields, and document them.
- Sparse fieldsets (`?fields=id,name`) only if consumers need them.

## 7. Idempotency
- GET, PUT and DELETE must be idempotent by design.
- POST operations that create resources, move money or trigger side effects accept an `Idempotency-Key` header (a client-generated UUID):
  1. On first receipt, store the key, a hash of the request body and the caller identity, then process.
  2. Store the response (status and body) against the key when done.
  3. On a repeat with the same key and same body hash, return the stored response without reprocessing.
  4. Same key with a different body: return 409 (or 422) with a problem `type` for key reuse.
  5. A repeat while the first is still processing: return 409 with `Retry-After`.
  6. Expire keys after an agreed window (24 hours is common).
- Use a unique constraint on the key column so concurrent duplicates can't both succeed.
- Optimistic concurrency for updates: return an `ETag`, require `If-Match` on PUT/PATCH, reply 412 on mismatch.

## 8. Security
- Every operation declares a security requirement in the spec; there are no accidental anonymous endpoints.
- OAuth 2.0 / OIDC bearer tokens (JWT validated for signature, issuer, audience, expiry) or mTLS for service-to-service traffic. API keys only for low-risk, server-to-server use, sent in a header, never in the URL.
- Authorise at object level: check the caller may access *this* customer or order (OWASP API1: broken object-level authorisation), and at property level for writes (no mass assignment of fields like `role` or `status`).
- Validate all input against the schema: types, formats, lengths, ranges, enums. Set maximum request body sizes.
- Rate-limit per client and return 429 with `Retry-After`.
- HTTPS only; HSTS at the edge. CORS allow-lists, never `*` with credentials.
- Outbound calls to user-supplied URLs need an allow-list (SSRF).
- Reference: OWASP API Security Top 10 (https://owasp.org/API-Security/).

## 9. Headers and observability
- Accept and propagate W3C Trace Context (`traceparent`) and return a correlation ID (`traceId` in errors, optionally an `X-Request-Id` header).
- `Content-Type` and `Accept` are checked; respond 415 or 406 as appropriate.
- Cache headers on GET: `ETag` and `Cache-Control` where data allows it; `Cache-Control: no-store` for sensitive data.
- Log one line per request: method, route template (not the raw URL with IDs if it contains personal data), status, latency, caller ID, trace ID.

## 10. Async and long-running operations
- Return 202 with `Location: /v1/operations/{id}`; the operation resource reports `status` (`pending`, `running`, `succeeded`, `failed`), result link or problem details.
- For events, publish CloudEvents-style envelopes (`id`, `source`, `type`, `time`, `data`) with a schema version, and document them in AsyncAPI if the project uses it.
- Webhooks: sign payloads (HMAC with a shared secret from configuration), include a timestamp to prevent replay, retry with backoff, and let receivers deduplicate by event ID.

## 11. GraphQL notes
- Schema-first; descriptions on every type and field. Nullable by default except where non-null is guaranteed.
- Mutations take a single `input` object and return a payload type with the result and `userErrors` for business validation; transport and auth errors go in the `errors` array with `extensions.code`.
- Connections (`edges`, `node`, `pageInfo`, `first`/`after`) for pagination with a maximum `first`.
- Limit query depth and complexity; disable introspection in production if policy requires it.
- Batch data loading (DataLoader) to avoid N+1 resolvers.
- Deprecate fields with `@deprecated(reason: "...")` rather than removing them.

## 12. Salesforce Apex REST and callouts
- `@RestResource(urlMapping='/v1/orders/*')` classes are `global with sharing`; keep them thin and delegate to a service class.
- Set `RestContext.response.statusCode` and write a problem-details body for errors; don't let unhandled exceptions return the platform's default error format.
- Enforce CRUD/FLS with `WITH USER_MODE` / `AccessLevel.USER_MODE`.
- Outbound callouts use Named Credentials (`callout:Payment_API/v1/charges`), never hardcoded endpoints or credentials. Set `req.setTimeout()` explicitly (maximum 120 seconds).
- Callouts can't follow uncommitted DML in the same transaction; move them to a Queueable with `Database.AllowsCallouts`.
- Test with `Test.setMock(HttpCalloutMock.class, ...)`; cover success, 4xx, 5xx and timeout (`CalloutException`) paths.

## 13. Contract quality checklist
- [ ] Every operation has `operationId`, `summary`, `tags`, security, request and response schemas, and examples.
- [ ] Every error response references the shared `Problem` schema with `application/problem+json`.
- [ ] Every collection has pagination parameters and a page envelope.
- [ ] POST operations with side effects declare the `Idempotency-Key` header.
- [ ] Schemas set `required`, `format`, `maxLength`, `minimum`/`maximum` and `additionalProperties` deliberately.
- [ ] No breaking changes against the previous published version, or a new major version is introduced.
