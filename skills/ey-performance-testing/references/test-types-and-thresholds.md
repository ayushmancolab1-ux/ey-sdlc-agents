# Test types and thresholds

## Test types

| Type | Question | Profile | Typical duration | Pass when |
|---|---|---|---|---|
| Smoke | Does the script work? | 1–2 VUs | 1 min | No errors; every check passes |
| Load | Do we meet SLOs at expected peak? | Ramp to peak arrival rate, hold | 15–60 min hold | All thresholds met during the hold |
| Stress | How does it behave above peak? | Steps of 25–50% above peak | 30–60 min | Degrades gracefully: errors are clean (429/503), recovers after the step down |
| Breakpoint | Where does it break? | Continuous ramp until a threshold fails | Until failure | Report the rate at first breach; no pass/fail |
| Spike | Does it survive a sudden burst? | Baseline → 5–10× within seconds → baseline | 10–20 min | Errors bounded during the spike; recovers to baseline latency within the agreed time |
| Soak | Does it degrade over time? | 70–80% of peak, constant | 4–12 h | No upward trend in latency, memory, connections or error rate |

## From SLO to threshold
1. Take the SLO (for example "99% of checkout requests complete in under 800 ms; 99.9% succeed").
2. Write each as a threshold over the hold period: `p(99) < 800` on the checkout tag, error rate `< 0.1%`.
3. Add a throughput floor so a test that silently sent less load can't pass: achieved rate ≥ 95% of the target rate.
4. Add an abort threshold for runaway errors (for example error rate > 5% for 1 minute) so broken runs stop early.

If there is no SLO, propose starting values and mark them as proposals: p95 < 500 ms and p99 < 1,000 ms for interactive APIs, error rate < 1%.

## k6 example (load test, open model)

```javascript
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  scenarios: {
    checkout: {
      executor: 'ramping-arrival-rate',
      startRate: 5, timeUnit: '1s', preAllocatedVUs: 50, maxVUs: 300,
      stages: [
        { target: 50, duration: '5m' },   // ramp to peak
        { target: 50, duration: '30m' },  // hold
        { target: 0, duration: '2m' },
      ],
      tags: { journey: 'checkout' },
    },
  },
  thresholds: {
    'http_req_duration{journey:checkout}': ['p(95)<400', 'p(99)<800'],
    'http_req_failed': [{ threshold: 'rate<0.001', abortOnFail: false },
                        { threshold: 'rate<0.05', abortOnFail: true, delayAbortEval: '1m' }],
    'checks': ['rate>0.99'],
  },
};

const BASE = __ENV.BASE_URL;

export default function () {
  const res = http.post(`${BASE}/orders`, JSON.stringify({ sku: 'TEST-1', qty: 1 }),
    { headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${__ENV.TOKEN}` } });
  check(res, { 'status 201': (r) => r.status === 201, 'has id': (r) => !!r.json('id') });
}
```

Run: `k6 run -e BASE_URL=https://perf.example.test -e TOKEN=$PERF_TOKEN checkout.js`. k6 exits non-zero when a threshold fails, which fails the CI step.

## Tool equivalents

| Concern | JMeter | Gatling | Locust |
|---|---|---|---|
| Open model | Throughput Shaping Timer or Arrivals Thread Group | `injectOpen(constantUsersPerSec(...))` | `constant_throughput` wait time or custom `LoadTestShape` |
| Thresholds | Assertions plus a results check (JMeter Maven/Gradle plugin or a post-run script on the JTL) | `assertions(global.responseTime.percentile(95).lt(400))` | `events.quitting` handler setting `environment.process_exit_code` |
| Parameter data | CSV Data Set Config | `csv(...).circular` feeder | Read a CSV in `on_start` |
| Correlation | JSON/Regex Extractor | `.check(jsonPath("$.id").saveAs("id"))` | Read from the response in the task |
| CLI run | `jmeter -n -t plan.jmx -l results.jtl -e -o report/` | `mvn gatling:test` or `gradle gatlingRun` | `locust --headless -u 100 -r 10 -t 30m` |

## Common mistakes
- Closed model (fixed users with no think time) hiding a slowdown, because slower responses mean fewer requests.
- Same user or same record for every request, so caches make the system look faster than reality.
- Load generator saturated (CPU over ~80%); watch it and scale out generators.
- Ignoring the warm-up: exclude the ramp from SLO evaluation or tag it separately.
