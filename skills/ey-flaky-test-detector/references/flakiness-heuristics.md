# Flakiness heuristics

How `scripts/flaky_tests.py` judges tests, and how to read its evidence.

## Inputs
- **JUnit XML** from any runner: a `<testsuites>` or `<testsuite>` root, with `<testcase classname name time>` children. A `<failure>` or `<error>` child means a failed execution; `<skipped>` means skipped (not counted as a run).
- A test's identity is `classname::name` (the suite name stands in when `classname` is missing). Every `<testcase>` occurrence in any file is one execution, so it doesn't matter whether a run wrote one file or one file per class.
- **Maven Surefire reruns** (`-Dsurefire.rerunFailingTestsCount=N`): each `<flakyFailure>`, `<flakyError>`, `<rerunFailure>` or `<rerunError>` child counts as one extra failed execution. A test with `flakyFailure` children passed on retry, which is flakiness inside a single run.
- Files that are not JUnit XML or can't be parsed are skipped and counted in `summary.files_skipped`. XML with inline DTD or entity declarations is refused.

| Runner | How to get JUnit XML |
|---|---|
| pytest | `pytest --junitxml={output_dir}/junit.xml` |
| Maven Surefire | `target/surefire-reports/TEST-*.xml`, or `-Dsurefire.reportsDirectory={output_dir}` |
| Gradle | `build/test-results/test/*.xml` |
| Jest | the `jest-junit` reporter (`JEST_JUNIT_OUTPUT_DIR`) |
| Vitest | `--reporter=junit --outputFile={output_dir}/junit.xml` |
| .NET | `dotnet test --logger "junit;LogFilePath={output_dir}/junit.xml"` (JunitXml.TestLogger) |
| Apex | `sf apex run test --result-format junit --output-dir {output_dir}` |

## Rules
| Rule | Fires when | Severity |
|---|---|---|
| EY-FLK-001 flaky | at least `--min-runs` executions and `0 < failures < runs` | `high` if failure rate ≥ 30%, `medium` if ≥ 10%, else `low` |
| EY-FLK-002 unstable duration | at least `--min-runs` timed executions, mean ≥ 0.1 s and coefficient of variation (stdev / mean) > 0.5 | `low` |
| EY-FLK-003 consistent failure | at least `--min-runs` executions, all failed | `info`: a real defect, not flakiness |

- Confidence is `high` with 10 or more executions, else `medium`.
- Tests with mixed outcomes but fewer than `--min-runs` executions aren't reported as findings. They are listed in `artifacts.inconsistent_below_min_runs`: collect more runs.
- Durations: mean and population standard deviation over executions that have a `time`. The CV makes fast and slow tests comparable; a CV above 0.5 means the duration often differs from the mean by half or more.
- **Most common failure message:** the first line of each failure's `message` (or text, or `type`), grouped after replacing numbers and hex addresses with `#`, so `Timeout after 5003ms` and `Timeout after 5011ms` count as one. The first original message of the group is shown with its count.

## `--rerun`: producing runs locally
`--rerun "<command>" --times N` **executes the user's command** N times (1 to 100):
- The command is split with `shlex` (on Windows, backslashes are kept and surrounding quotes dropped) and run **without a shell**, so pipes, `&&` and redirection don't work. Wrap them in a script if needed.
- The working directory is `--path`. Each run gets `EY_RUN_INDEX=0..N-1` in its environment and a fresh temporary `{output_dir}`. The temporary folders are deleted when the script ends.
- Each run has a `--timeout` (default 1800 s). A run that times out is recorded as `null` in `summary.reruns.exit_codes` and counted in `timeouts`; the next run still starts.
- A non-zero exit code is expected when tests fail and is not an error. A command that isn't found exits with code 3.
- With `--results GLOB` as well, matching files are copied into the run's folder after each run (for runners that always write to a fixed path). Clean old result files first, or they will be counted in every run.

Only run commands the user has approved, and point them at the suspect tests rather than the whole suite.

## Likely causes, by symptom
| Symptom in the evidence | Likely cause | Where to look |
|---|---|---|
| `Timeout`, `waiting for`, `did not complete` with a high duration CV | async waits, fixed sleeps, slow external calls | `sleep`, polling, `await` without a condition, network clients |
| Passes alone, fails in the full suite | shared state or test ordering | static/global variables, singletons, a shared database or files, missing teardown |
| `Connection refused/reset`, HTTP 5xx | a real external dependency | mock or containerise it; add a health check |
| Assertion on dates or times, fails near midnight or in another zone | clock or time-zone dependence | `now()`, default time zone, DST |
| Different values each failure | randomness or unordered collections | unseeded random, set/map iteration order, parallel execution |
| `ConcurrentModification`, deadlock, intermittent NPE | race condition | threads, parallel test workers, async callbacks |
| Fails only on CI | environment differences | CPU limits, locale, file-system case, missing environment variables |
| Apex `UNABLE_TO_LOCK_ROW`, mixed DML | org data and locking | `@isTest(SeeAllData=true)`, parallel Apex tests, shared records |

## Recommended actions
1. **Fix** when the cause is clear: replace sleeps with condition waits, isolate state, seed randomness, freeze the clock, mock external calls.
2. **Quarantine** (a tagged, non-blocking suite plus a ticket) when the fix will take time. The team decides; the agent proposes.
3. **Collect more runs** when confidence is `medium` or the test is in `inconsistent_below_min_runs`.
4. Never add blanket retries to hide flakiness: they make real regressions intermittent too.
