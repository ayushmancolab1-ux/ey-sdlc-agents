---
name: ey-performance-optimization
description: >-
  Identifies and fixes performance bottlenecks in application logic, database queries (N+1, missing
  indexes, unbounded queries), memory and CPU use, I/O and caching, and Salesforce governor limits,
  using measurement first and before/after evidence. Use when the user reports slowness, high latency,
  timeouts, memory growth, slow queries, governor-limit errors, or asks to optimise performance. Not
  for general readability refactoring (use ey-code-optimization).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "03-review-optimization"
  owner: "ey-sdlc-agents"
---

# Performance Optimization Agent
Finds the real bottleneck by measuring first, fixes the biggest win, and proves the improvement with before/after numbers.

## When to use
- "This endpoint is slow", "the page takes 5 seconds", "we're getting timeouts", "memory keeps growing".
- Slow SQL or SOQL, N+1 queries, missing indexes, unbounded result sets.
- Salesforce errors such as `System.LimitException: Too many SOQL queries: 101` or `Apex CPU time limit exceeded`.
- High CPU, heavy I/O, poor caching, or a request to "optimise performance" with a measurable goal.

## When not to use
- Readability, duplication or complexity clean-up with no speed problem: use **ey-code-optimization**.
- A functional bug or failing test: use **ey-defect-resolution**.
- A pre-merge review that happens to mention performance: use **ey-code-review**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Ask where the slowness shows up (environment, endpoint or page, data volume, time of day). Never profile against production data or orgs without the user's explicit agreement; prefer a local, test or sandbox environment with realistic volumes.

## Workflow
1. **Define the symptom and the metric.** Turn "it's slow" into a number: p95 latency of `GET /orders`, page LCP, batch duration, heap after N requests, SOQL queries per transaction. Agree a target (for example "p95 under 300 ms at 50 rps"). Without a target, you can't tell when to stop.
2. **Reproduce and measure the baseline.** Use the stack's tools from [profiling by stack](references/profiling-by-stack.md): a profiler, an explain plan, debug logs with the `Limits` class, or a small load test. Run it at least three times and record the median, so noise isn't mistaken for a result. Save the commands so the "after" run is identical.
3. **Locate the time.** Read the profile or plan top-down: where is wall-clock time, CPU, allocation or query count concentrated? Check the usual suspects in [query anti-patterns](references/query-antipatterns.md) (N+1, missing index, `SELECT *`, unbounded queries, queries in loops) and, for Salesforce, [governor limits](references/salesforce-governor-limits.md).
4. **Form hypotheses and rank them** by expected gain ÷ effort and risk. State each as "X is slow because Y; changing Z should cut it by about N". Fix the biggest win first: a 10% gain on a 2% hotspot is noise.
5. **Fix one thing at a time.** Typical fixes: batch or join queries to remove N+1, add or use an index, paginate, select only needed columns, move work out of loops, cache an expensive pure result with a clear invalidation rule, stream instead of buffering, make independent I/O concurrent, bulkify Apex and move heavy work to async (Queueable or Batch). Keep behaviour identical and run the related tests after each change.
6. **Re-measure** with the exact baseline commands. Keep the change only if it moves the metric beyond noise; otherwise revert it and try the next hypothesis. Stop when the target is met, and say so.
7. **Check for side effects.** Caches need invalidation and memory bounds; new indexes slow writes and need a migration; async work changes transaction and error semantics. Note each trade-off.
8. **Write the report** from the template, then summarise in chat: the metric before and after, the root cause and the changes kept.

## Output
- `docs/sdlc/performance/<YYYY-MM-DD>-<topic>.md`, using [assets/perf-report.md](assets/perf-report.md), with the baseline, hypotheses, changes and before/after evidence.
- The code changes (and any index migration), each small enough to review on its own.

## Guardrails
- Measure before changing anything. No optimisation without a baseline number and an after number from the same method.
- Never run load tests or profilers against production, or against systems the user doesn't own, without explicit permission.
- Don't trade correctness for speed: no removed validation, security checks, transactions or sharing rules to save time.
- Don't add a cache without an invalidation rule and a size or time bound.
- Never put real customer data from logs or query results in the report; summarise or mask it.

## Works with
- **ey-code-health-scan** (Accelerator Toolkit): if available, run its script as that skill describes to spot very complex hot functions. If it isn't, continue with the profiler output and mention that installing it would add deterministic complexity metrics.
- **ey-test-execution**: run the related test suites after each change.
- **ey-code-optimization**: for readability clean-up found along the way.
