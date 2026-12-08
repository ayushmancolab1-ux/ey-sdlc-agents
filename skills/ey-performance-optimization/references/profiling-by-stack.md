# Profiling and measurement by stack

Pick the lightest tool that answers the question. Record the exact command so the "after" run is identical. Run each measurement at least three times and use the median.

## Choosing the measurement

| Symptom | Measure first |
|---|---|
| One endpoint or page slow | Request timing + a CPU/wall profile of that request; query count per request |
| Slow under load only | Load test (p50/p95/p99, error rate, throughput) while watching CPU, pool usage and GC |
| Memory grows over time | Heap snapshots before and after N iterations; compare retained objects |
| Slow query | Explain plan with actual row counts; query statistics |
| Batch or job slow | Per-step timings, rows per step, commit frequency |
| Salesforce limit errors | Debug log with `Limits` calls; count SOQL/DML per transaction |
| Front-end sluggish | Core Web Vitals (LCP, INP, CLS), the browser Performance panel, bundle size |

## Java / Spring Boot
- **CPU and allocation:** Java Flight Recorder.
  `java -XX:StartFlightRecording=duration=120s,filename=app.jfr -jar app.jar`
  or on a running JVM: `jcmd <pid> JFR.start duration=120s filename=app.jfr`. Open in JDK Mission Control.
- **Flame graphs:** async-profiler, `asprof -d 60 -e cpu -f flame.html <pid>` (use `-e alloc` for allocations, `-e wall` for blocking I/O).
- **Heap:** `jcmd <pid> GC.heap_info`, `jmap -histo:live <pid> | head -30`, `jcmd <pid> GC.heap_dump heap.hprof` (open in Eclipse MAT; look at dominator tree).
- **GC:** `-Xlog:gc*:file=gc.log` and check pause times and frequency.
- **Threads and pools:** `jcmd <pid> Thread.print` for blocked threads; HikariCP metrics (`hikaricp.connections.pending`) via Actuator.
- **SQL count and timing:** `spring.jpa.properties.hibernate.generate_statistics=true` and `logging.level.org.hibernate.SQL=DEBUG` (test environments only), or a datasource proxy. Count statements per request; more than a handful for one entity list usually means N+1.
- **Micro-benchmarks:** JMH. Never time with `System.currentTimeMillis()` in a loop; JIT warm-up distorts it.

## Node.js / TypeScript (server)
- **CPU:** `node --cpu-prof app.js` writes a `.cpuprofile`; open in Chrome DevTools (Performance tab) or `npx speedscope`.
- **Interactive:** `node --inspect app.js`, then `chrome://inspect` for CPU profiles and heap snapshots.
- **Heap:** `node --heap-prof app.js`; or take two heap snapshots in DevTools and use the Comparison view.
- **Event-loop delay:** `perf_hooks.monitorEventLoopDelay()`; sustained delay > 50 ms points at synchronous CPU work on the main thread.
- **Clinic.js:** `npx clinic doctor -- node app.js` for a first diagnosis; `clinic flame` / `clinic bubbleprof` for detail.
- **Benchmarks:** `tinybench`, `vitest bench` or `benchmark.js`.

## Browser / React / Angular
- **Lab:** Lighthouse (DevTools or `npx lighthouse <url> --view`), the DevTools Performance panel (look for long tasks > 50 ms), and the Network panel (waterfall, payload size, caching headers).
- **Field:** the `web-vitals` library for LCP, INP and CLS from real users.
- **React:** React DevTools Profiler (commit durations, why each component rendered); look for unstable props, context fan-out and missing memoisation on genuinely expensive components.
- **Angular:** Angular DevTools profiler; check change detection strategy (`OnPush`) and `trackBy` on large lists.
- **Bundle:** `source-map-explorer`, `webpack-bundle-analyzer`, `vite-bundle-visualizer`, or `npx next build` output for route sizes.

## Python
- **CPU:** `python -m cProfile -o out.prof app.py`, then `python -m pstats out.prof` (`sort cumulative`, `stats 30`) or `snakeviz out.prof`.
- **Sampling, no code change:** `py-spy record -o profile.svg --pid <pid>` or `py-spy top --pid <pid>`.
- **Memory:** `tracemalloc` (snapshot compare), `memray run app.py`; `scalene` for CPU + memory per line.
- **Django:** Django Debug Toolbar (SQL panel), `connection.queries` in tests, `assertNumQueries` to lock a fix in.
- **SQLAlchemy:** `echo=True` on the engine in test, or event listeners to count statements.
- **Benchmarks:** `pytest-benchmark`, `timeit`.

## .NET / C#
- **Live counters:** `dotnet-counters monitor -p <pid> --counters System.Runtime` (CPU, GC heap, thread-pool queue).
- **Traces:** `dotnet-trace collect -p <pid>`, open in PerfView or Visual Studio.
- **Memory:** `dotnet-gcdump collect -p <pid>`; Visual Studio Diagnostic Tools.
- **EF Core:** `LogTo(Console.WriteLine, LogLevel.Information)` or `EnableSensitiveDataLogging` in test only; watch for client-side evaluation and N+1 from lazy loading.
- **Benchmarks:** BenchmarkDotNet.

## Go
- `import _ "net/http/pprof"` then `go tool pprof http://localhost:6060/debug/pprof/profile?seconds=30` (CPU) or `/heap`; `go test -bench . -benchmem -cpuprofile cpu.out`.

## Databases
| Engine | Plan with actuals | Workload view |
|---|---|---|
| PostgreSQL | `EXPLAIN (ANALYZE, BUFFERS) <query>` | `pg_stat_statements` (top by `total_exec_time`), `auto_explain` |
| MySQL 8 | `EXPLAIN ANALYZE <query>` (8.0.18+), `EXPLAIN FORMAT=TREE` | slow query log, `performance_schema` digests |
| SQL Server | Actual execution plan; `SET STATISTICS IO, TIME ON` | Query Store, `sys.dm_exec_query_stats` |
| Oracle | `EXPLAIN PLAN FOR …` + `DBMS_XPLAN.DISPLAY`; `DBMS_XPLAN.DISPLAY_CURSOR` for actuals | AWR / ASH reports |
| MongoDB | `.explain("executionStats")` | profiler (`db.setProfilingLevel(1)`) |

Read plans for: sequential/full scans on large tables, estimated vs actual row mismatches (stale statistics), sorts and hashes spilling to disk, nested loops over many rows, and key lookups per row. `ANALYZE` runs the statement: never use it on writes outside a transaction you roll back.

## Salesforce (Apex, SOQL, LWC)
- **Debug logs:** set a trace flag with log level `Apex Code: FINEST`, `Apex Profiling: FINEST`, `Database: FINEST` on the running user (sandbox), reproduce, then `sf apex list log --target-org <alias>` and `sf apex get log --log-id <id> --target-org <alias>`. Stream with `sf apex tail log --target-org <alias>`.
- **Cumulative limits:** the end of each debug log has a `LIMIT_USAGE_FOR_NS` block (SOQL, DML, CPU, heap). In code, log `Limits.getQueries()` / `Limits.getLimitQueries()`, `Limits.getCpuTime()`, `Limits.getHeapSize()` at key points.
- **Query selectivity:** Developer Console Query Plan tool (enable in Preferences), or the REST `explain` endpoint, shows cost and whether an index is used. Cost below 1 means selective.
- **Bulk tests:** time a test that inserts or updates 200 records (one trigger chunk) and assert limit usage with `Limits` inside `Test.startTest()` / `Test.stopTest()`.
- **LWC:** browser Performance panel plus Lightning debug mode in a sandbox only; check wire adapter calls and `@wire` re-fetch loops; use `refreshApex` deliberately.
- **Apex Replay Debugger** (VS Code Salesforce extensions) to step through a captured log.

## Load testing
- **k6:** `k6 run --vus 50 --duration 2m script.js`, with thresholds such as `http_req_duration: ['p(95)<300']`.
- **JMeter** (`jmeter -n -t plan.jmx -l results.jtl`) or **Gatling** for JVM teams.
- Warm up first, run long enough for GC and caches to settle (at least a few minutes), and record p50/p95/p99, throughput and error rate. Never point a load test at production or shared third-party APIs without permission.
