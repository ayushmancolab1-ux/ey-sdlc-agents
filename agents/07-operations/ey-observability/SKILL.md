---
name: ey-observability
description: >-
  Instruments a service so it can be operated: structured JSON logging with correlation IDs, RED and
  USE metrics, distributed tracing with OpenTelemetry, SLIs and SLOs with error budgets, multi-window
  burn-rate alerts and dashboards as code. Use when the user asks to add logging, metrics, tracing, an
  SLO, alerting, a Grafana or Azure Monitor dashboard, or to make a service observable before go-live.
  Covers OpenTelemetry SDKs, Prometheus, Micrometer, Application Insights, Datadog and Salesforce
  event monitoring. Not for load or stress tests (use ey-performance-testing), tuning slow code (use
  ey-performance-optimization) or alert response steps (use ey-runbook-authoring).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "07-operations"
  owner: "ey-sdlc-agents"
---

# Observability Agent
Adds the logs, metrics, traces, SLOs and alerts a team needs to know a service is healthy, and to find out why when it isn't.

## When to use
- "Add structured logging and a correlation ID to the order service."
- "Instrument this API with OpenTelemetry tracing", "expose Prometheus metrics".
- "Define SLOs for checkout and alert on burn rate", "our alerts are too noisy".
- "Create a Grafana dashboard as code for this service."
- A service is heading to production and has no monitoring plan.

## When not to use
- Generating load to measure throughput or find breaking points: use **ey-performance-testing**.
- Making slow code faster once the bottleneck is known: use **ey-performance-optimization**.
- Writing the step-by-step response to an alert: use **ey-runbook-authoring**.
- Investigating a live outage: use **ey-incident-triage**.
- Provisioning the monitoring platform itself (workspaces, collectors, clusters): use **ey-infrastructure-as-code**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find what already exists: logging library and format, metrics registry, tracing SDK, exporters, alert rules and dashboards in the repo. Extend the existing stack; don't add a second one.
- Ask which backend the team uses (Prometheus/Grafana, Azure Monitor, CloudWatch, Datadog, Splunk) if the repo doesn't show it.

## Workflow
1. **Identify the critical user journeys** (for example "place order", "log in") and the service's dependencies. SLOs and alerts follow journeys, not hosts.
2. **Assess the gaps** against the [instrumentation checklist](references/instrumentation-checklist.md): logs, metrics, traces, health endpoints, dashboards, alerts. Report what is missing before changing code.
3. **Structured logging.** JSON logs with timestamp, level, service, environment, version, trace and span IDs, and a correlation ID propagated across calls. Log events, not narratives; never log secrets, tokens or personal data.
4. **Metrics.** RED (rate, errors, duration as a histogram) for every inbound endpoint and outbound dependency; USE (utilisation, saturation, errors) for pools, queues and hosts. Keep label cardinality bounded: no user IDs, emails or raw URLs as labels.
5. **Tracing.** Use OpenTelemetry auto-instrumentation where the stack supports it, add manual spans only around meaningful business steps, propagate W3C trace context, and set a sampling policy.
6. **SLIs and SLOs.** For each journey define the SLI as good events over valid events, a target and a window, with the [SLO and alerting guide](references/slo-and-alerting.md). Agree targets with the user; don't invent business commitments.
7. **Alerts.** Page on fast and slow SLO burn rate; send cause-based signals (CPU, queue depth) to tickets or dashboards, not pages. Every paging alert has a severity, an owner and a runbook link, even if the runbook is still to be written.
8. **Dashboards as code** in the repo's format (Grafana JSON or Jsonnet, Terraform, Bicep, Datadog JSON): SLO status and error budget first, then RED per endpoint, then dependencies and saturation.
9. **Verify.** Run the service or its tests locally and show a sample log line, a metric scrape or a trace if possible; otherwise list what the user should check after deploy.

## Output
- Instrumentation code, configuration, alert rules and dashboard files in the repository.
- `docs/sdlc/operations/<service>-observability.md`: journeys, SLIs and SLOs, alert list with severity and runbook link, dashboards, and gaps still open.

## Guardrails
- Never log or label with secrets, tokens, passwords, full card numbers or personal data; redact at the source.
- Don't add a new observability vendor or agent dependency without asking.
- Don't create a paging alert without an owner and a runbook link.
- Keep metric label cardinality bounded and say what each new metric costs if the backend bills by series.
- SLO targets are the user's decision; propose, don't impose.

## Works with
- **ey-runbook-authoring**: writes the runbook each paging alert links to.
- **ey-incident-triage**: relies on these signals during incidents and reports gaps back.
- **ey-deployment-strategy**: uses the SLIs as canary and rollback triggers.
- **ey-performance-testing**: uses the dashboards to read load-test results.
- **ey-infrastructure-as-code**: provisions collectors, workspaces and alert routing.
