---
name: ey-performance-testing
description: >-
  Designs and writes performance tests (load, stress, soak, spike and breakpoint) with k6, Apache JMeter,
  Gatling or Locust, sets pass/fail thresholds from the service's SLOs, and produces a results report that
  compares latency percentiles, error rate and throughput with the targets. Use when the user asks for a
  load test, stress test, soak or endurance test, capacity test, a k6 or JMeter script, performance
  thresholds in CI, or an analysis of load test results. Covers workload models from production traffic,
  think time, ramp profiles, parameterised test data and correlation of dynamic tokens. Not for profiling
  or fixing slow code (use ey-performance-optimization) or for production monitoring and alerts (use
  ey-observability).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "04-testing-security"
  owner: "ey-sdlc-agents"
---

# Performance Testing Agent
Writes repeatable performance tests that pass or fail against agreed SLOs, and reports the results in terms the release decision can use.

## When to use
- "Write a k6 load test for the orders API", "we need a JMeter plan for checkout at 500 users".
- "Run a soak test overnight to find memory leaks", "what's our breaking point?", "add a spike test for the sale launch".
- "Fail the pipeline if p95 latency goes over 300 ms."
- "Here are the Gatling results, did we pass?"

## When not to use
- Finding and fixing why something is slow (profiling, query tuning, caching): use **ey-performance-optimization**.
- Production dashboards, SLO burn-rate alerts and tracing: use **ey-observability**.
- Functional API or UI tests: use **ey-test-case-generation**.
- Generating the large data set the test needs: use **ey-test-data-generation**.
- Wiring the stage into the pipeline itself: use **ey-cicd-pipeline** (this skill supplies the command and thresholds).

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find any existing performance tests (`perf/`, `load-tests/`, `*.jmx`, `k6/`, `gatling/`, `locustfile.py`) and use that tool. If there are none, default to **k6** for HTTP and gRPC APIs unless the team names another.
- Find the SLOs or non-functional requirements (`docs/sdlc/requirements/`, design docs, the observability config). If there are none, ask; without targets a test can't pass or fail.
- Load [test types and thresholds](references/test-types-and-thresholds.md).

## Workflow
1. **State the question the test answers.** "Does checkout meet p95 < 400 ms at peak?" (load), "where does it break?" (stress or breakpoint), "does it degrade over eight hours?" (soak), "does it survive a 10× burst?" (spike). Pick the profile from [test types](references/test-types-and-thresholds.md).
2. **Build the workload model.** From production analytics or logs, or the design's estimates: the user journeys, their mix (for example 70% browse, 20% search, 10% buy), the peak arrival rate, think time and data variety. Prefer an arrival-rate (open) model for APIs, so a slow system doesn't quietly reduce the load.
3. **Turn SLOs into thresholds.** Latency percentiles per journey (p95, p99), error rate, and throughput floor, written as the tool's native assertions (k6 `thresholds`, JMeter assertions plus a results check, Gatling `assertions`, Locust a fail check on exit). Add an abort-on-fail for error rate so a broken run stops early.
4. **Write the scripts.** One scenario per journey, a shared config for base URL and credentials read from environment variables, parameterised data from CSV or JSON files, correlation of dynamic values (tokens, IDs, CSRF) from earlier responses, tagged requests so results group by endpoint, and checks on every response, not only the status code.
5. **Plan the environment.** Name the target environment and its size compared with production, the data volume, the load generator location, and what else runs at the same time. Results from a half-size environment need saying so in the report.
6. **Run a smoke test first** (one or two virtual users for a minute) to prove the script works before any real load. Run only against an environment the user has confirmed is allowed.
7. **Analyse and report** with the [results report](references/results-report.md): pass or fail per threshold, percentiles over time, the point where latency or errors bent, server-side metrics if available (CPU, memory, connection pools, GC, database), and the likely bottleneck with evidence. Hand the bottleneck to **ey-performance-optimization**.

## Output
- Test scripts and data files in the repo's performance test folder, with a README line on how to run each.
- The CI command and thresholds, so the pipeline fails on a breach.
- `docs/sdlc/test/<YYYY-MM-DD>-performance-<scope>.md` from the [results report](references/results-report.md) after a run.

## Human gate
Before running anything above smoke level, confirm the target and the load:

*"About to run a <type> test at up to <n> requests per second against <environment URL> for <duration>. Is this environment approved for load and are its owners aware? Reply **go** or **change: …**"*

## Guardrails
- Never load-test production or a third-party service without written approval from its owner; you can cause an outage or breach terms of use.
- No credentials in scripts; read them from environment variables or the CI secret store.
- Use synthetic test accounts and data only.
- Don't report averages as the result; report percentiles and error rate against the thresholds.
- Don't change thresholds after a run to make it pass. If the targets are wrong, say so and get them changed at the source.

## Works with
- **ey-requirements-analyst**: supplies the non-functional requirements behind the thresholds.
- **ey-test-data-generation**: builds the volume data and parameter files.
- **ey-performance-optimization**: fixes the bottlenecks the report finds, then this skill reruns the test.
- **ey-observability**: provides the server-side metrics read during the run.
- **ey-cicd-pipeline**: adds the performance stage with these thresholds.
- **ey-release-readiness**: reads the results report as release evidence.
