# Instrumentation checklist

Mark each item Present, Added, Not applicable (with reason) or Gap (listed in the observability document).

## Logs
- [ ] Structured (JSON) output in every environment above local.
- [ ] Standard fields: `timestamp` (UTC, ISO 8601), `level`, `service`, `env`, `version`, `trace_id`, `span_id`, `correlation_id`, `message`, `event`.
- [ ] Correlation ID accepted from the inbound request header, generated if absent, passed on outbound calls and queues.
- [ ] Errors are logged once, at the boundary that handles them, with the exception type and stack.
- [ ] No secrets, tokens, passwords, session IDs or personal data; a redaction filter covers known fields.
- [ ] Levels are used consistently: ERROR needs action, WARN is unexpected but handled, INFO is a business event, DEBUG is off in production.
- [ ] Log volume is reasonable: no per-item logs inside hot loops.

## Metrics
- [ ] RED for every inbound endpoint: request count, error count (by status class), duration histogram.
- [ ] RED for every outbound dependency (database, HTTP clients, queues), labelled by dependency name.
- [ ] USE for connection pools, thread pools, queues and consumers: utilisation, saturation (queue depth, wait time), errors.
- [ ] Runtime metrics (GC, heap, event-loop lag, CPU, memory) from the standard library or agent.
- [ ] Business counters for the critical journeys (orders placed, logins succeeded).
- [ ] Labels have bounded values: route templates, not raw paths; no user, tenant-per-user or request IDs.
- [ ] Histogram buckets cover the SLO threshold.

## Traces
- [ ] OpenTelemetry SDK or the platform's equivalent, with service name and version as resource attributes.
- [ ] W3C `traceparent` propagated over HTTP and message headers.
- [ ] Inbound requests, outbound calls and database queries produce spans (auto-instrumentation where possible).
- [ ] Manual spans around significant business steps, with low-cardinality attributes.
- [ ] Sampling policy stated (for example parent-based, 10% head sampling, errors always kept).
- [ ] Logs carry the trace and span IDs so logs and traces join.

## Health and readiness
- [ ] Liveness endpoint checks the process only; readiness checks critical dependencies with timeouts.
- [ ] Health endpoints are excluded from SLI counts and from access logs.

## Alerts and dashboards
- [ ] Each critical journey has an SLO and burn-rate alerts.
- [ ] Every paging alert has severity, owner, description and a runbook link.
- [ ] Dashboards live in the repository and are deployed by pipeline, not edited by hand.
- [ ] Dashboard order: SLO and error budget, RED per endpoint, dependencies, saturation, deploy markers.

## Stack notes
- **Java / Spring Boot**: Micrometer with the Prometheus or OTLP registry; OpenTelemetry Java agent; Logback JSON encoder with MDC for IDs.
- **Node / TypeScript**: `@opentelemetry/sdk-node` with auto-instrumentations; pino or winston JSON logger with trace context.
- **.NET**: `OpenTelemetry.Extensions.Hosting`; Serilog or built-in JSON console logger with scopes.
- **Python**: `opentelemetry-distro` auto-instrumentation; `structlog` or `logging` with a JSON formatter.
- **Salesforce**: Event Monitoring and Platform Events for custom telemetry; a logging framework writing to a custom object or event, never `System.debug` alone in production.
