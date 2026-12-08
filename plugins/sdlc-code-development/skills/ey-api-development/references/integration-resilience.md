# Integration resilience patterns

Every call to another system can be slow, fail, or succeed without you hearing about it. These patterns keep one bad dependency from taking your service down and keep data consistent across systems. Use the resilience library the repo already has before adding one:

| Stack | Usual library |
|---|---|
| Java / Spring | Resilience4j (`spring-cloud-starter-circuitbreaker-resilience4j` or `resilience4j-spring-boot3`), Spring Retry |
| .NET | `Microsoft.Extensions.Http.Resilience` (Polly v8) with `AddStandardResilienceHandler()` |
| Node / TS | `cockatiel`, `opossum`, or `p-retry`; `AbortSignal.timeout()` for timeouts |
| Python | `tenacity` for retry; `httpx` timeouts; `pybreaker` for circuit breaking |
| Salesforce Apex | No library: `HttpRequest.setTimeout`, Queueable retries, Platform Events, custom metadata for limits |

Order the policies from outside in: **bulkhead → circuit breaker → retry → timeout (per attempt) → call**. An overall deadline wraps everything so retries can't exceed the caller's budget.

## 1. Timeouts
- Set connect and read (response) timeouts explicitly on every client. Library defaults are often infinite or 100 seconds and will exhaust threads.
- Choose from the dependency's observed latency: per-attempt timeout ≈ p99 latency × 1.5, rounded up. Typical starting points: connect 2 s, read 5 s for interactive calls; longer only for known batch endpoints.
- Total budget: the sum of all attempts and backoff must fit inside the caller's own timeout (minus your processing time). Propagate a deadline downstream when the stack supports it (gRPC deadlines, `CancellationToken`, `AbortSignal`).
- On timeout, assume the operation **may have succeeded**. Only retry if it is idempotent or carries an idempotency key.
- Make timeouts configuration, not constants.

## 2. Retries
Retry only when all of these hold:
1. The failure is transient: connection reset, timeout, HTTP 408, 429, 502, 503, 504. Never retry 400, 401, 403, 404, 409, 422.
2. The operation is idempotent (GET, PUT, DELETE) or the request carries an `Idempotency-Key` the server honours.
3. There is retry budget left (attempts and total time).

Rules:
- **Bounded:** 2 to 3 retries for interactive calls (3 to 4 total attempts). More for background jobs with longer budgets.
- **Exponential backoff with full jitter:** `sleep = random(0, min(cap, base * 2^attempt))`, e.g. base 200 ms, cap 5 s. Jitter stops clients retrying in lockstep and hammering a recovering service.
- **Honour `Retry-After`** on 429 and 503 when present.
- **Retry in one layer only.** If the gateway, the client library and your code all retry 3 times, one failure becomes 27 calls.
- Log each retry at DEBUG/WARN with attempt number and reason; emit a metric for retries and exhaustion.

```yaml
# Resilience4j (application.yml)
resilience4j:
  retry:
    instances:
      payments:
        maxAttempts: 3
        waitDuration: 200ms
        enableExponentialBackoff: true
        exponentialBackoffMultiplier: 2
        enableRandomizedWait: true
        retryExceptions: [java.io.IOException, java.util.concurrent.TimeoutException]
        ignoreExceptions: [com.example.payments.ClientErrorException]
```

```csharp
// .NET 8+: sensible defaults for retry, circuit breaker and timeouts in one call
builder.Services.AddHttpClient<PaymentsClient>(c => c.BaseAddress = new Uri(config["Payments:BaseUrl"]!))
    .AddStandardResilienceHandler();
```

## 3. Circuit breaker
Stops calling a dependency that is clearly failing, so you fail fast instead of piling up waiting threads, and gives the dependency room to recover.
- **Closed:** calls flow; failures and slow calls are counted over a sliding window (e.g. last 50 calls or 30 s).
- **Open:** when the failure rate passes a threshold (e.g. 50% with at least 20 calls), calls fail immediately for a wait period (e.g. 30 s).
- **Half-open:** a few trial calls; success closes the circuit, failure reopens it.
- Count timeouts and 5xx as failures; don't count 4xx client errors (they say nothing about the dependency's health).
- Use one breaker per dependency (or per endpoint if they fail independently), not one global breaker.
- When open, return a **fallback** if one is meaningful (cached value, default, "try later" problem response with 503 and `Retry-After`). Don't fake success.
- Expose breaker state as a metric and alert when a breaker stays open.

## 4. Bulkhead
Isolates resources so one slow dependency can't consume every thread or connection.
- Give each downstream dependency its own connection pool and concurrency limit (semaphore or bounded thread pool), sized from expected throughput × latency (Little's law: concurrency ≈ requests per second × seconds per request, plus headroom).
- Reject quickly when the bulkhead is full (and return 503) rather than queueing without limit.
- Separate pools for interactive and batch traffic so a nightly job can't starve user requests.
- In Node, cap concurrent outbound requests per host (agent `maxSockets`, or a limiter); the event loop has no thread pool to protect you.

## 5. Fallbacks and graceful degradation
- Decide per call what the user sees when the dependency is down: cached data with a "last updated" note, a reduced feature, or a clear error.
- Never use a fallback that silently loses writes. Queue them (outbox) or fail clearly.

## 6. Transactional outbox
Use when a service must update its database **and** publish an event or call another system, and both must happen.
The problem: writing to the database then publishing to a broker is a dual write. If the process dies in between, the systems disagree.

1. In the same local transaction as the business change, insert a row into an `outbox` table:
   `id (UUID), aggregate_type, aggregate_id, event_type, payload (JSON), created_at, published_at NULL`.
2. A relay (scheduled poller, or change data capture such as Debezium) reads unpublished rows in order, publishes them, then marks them `published_at`.
3. Delivery is **at least once**: consumers must be idempotent. Include the outbox `id` as the message ID; consumers store processed IDs (an inbox table) and skip duplicates.
4. Keep ordering per aggregate by publishing with the aggregate ID as the partition or message group key.
5. Purge or archive published rows on a schedule.

```sql
CREATE TABLE outbox (
  id            UUID PRIMARY KEY,
  aggregate_type VARCHAR(100) NOT NULL,
  aggregate_id  VARCHAR(100) NOT NULL,
  event_type    VARCHAR(100) NOT NULL,
  payload       JSONB        NOT NULL,
  created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
  published_at  TIMESTAMPTZ
);
CREATE INDEX outbox_unpublished ON outbox (created_at) WHERE published_at IS NULL;
```
Salesforce equivalent: publish a Platform Event with "Publish After Commit" behaviour, or insert a custom outbox object record processed by a Queueable.

## 7. Idempotent consumers
- Every message carries a unique ID. Record processed IDs (with a unique constraint) in the same transaction as the side effect.
- Make handlers safe to run twice: upserts by natural key, conditional updates (`WHERE version = ?`), "set" rather than "increment" where possible.
- Poison messages: after N failed attempts, move to a dead-letter queue with the error, alert, and provide a replay tool. Never drop silently.

## 8. Sagas (multi-step business transactions)
- For workflows spanning services (reserve stock → charge → ship), use a saga: each step has a compensating action (release stock, refund).
- Orchestrated sagas (one coordinator) are easier to follow; choreographed sagas (events) suit loosely coupled teams. Record saga state durably.

## 9. Rate limits and back-pressure
- Respect the provider's limits: client-side rate limiter per credential, honour 429 and `Retry-After`.
- For bulk sync jobs, batch requests and use the provider's bulk APIs (for example, Salesforce Bulk API 2.0 for large data volumes).

## 10. Security of integrations
- Credentials come from a secrets store or platform credential (Named Credentials, managed identity, workload identity), never source or plain config.
- Validate TLS certificates; never disable verification, even in lower environments.
- Validate and size-limit every inbound payload from partners like any untrusted input.
- Verify webhook signatures and timestamps before processing.

## 11. Testing resilience
- Unit-test policies with a fake client: N failures then success (retry works), permanent 4xx (no retry), timeouts (timeout fires, breaker opens after threshold).
- Integration-test with WireMock, MockServer, MSW or Testcontainers (Toxiproxy for latency and dropped connections).
- Apex: `HttpCalloutMock` returning 500, 503 and throwing `CalloutException` for timeouts.
- Assert that retries stop at the limit and that non-idempotent calls without a key are not retried.

## 12. Checklist per outbound dependency
- [ ] Connect and read timeouts set from configuration.
- [ ] Retries bounded, with jittered backoff, only on transient errors, only for idempotent or keyed operations, in one layer.
- [ ] Circuit breaker per dependency with metrics.
- [ ] Bulkhead or connection pool limit sized and separated from batch traffic.
- [ ] Fallback behaviour decided and visible to the user.
- [ ] Dual writes replaced by an outbox; consumers idempotent; DLQ in place.
- [ ] Credentials from a secrets store; TLS verified.
- [ ] Failure paths covered by tests.
