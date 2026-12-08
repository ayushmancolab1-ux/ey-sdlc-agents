# Debugging playbook

**Reproduce → hypothesis → evidence → minimal fix → regression test.** Each step has an exit condition. Don't move on until it is met.

| Step | Exit condition |
|---|---|
| 1. Reproduce | A command or test that fails the same way every time (or with a known rate for intermittent bugs) |
| 2. Hypothesis | One written, falsifiable statement of the cause |
| 3. Evidence | An observation that the hypothesis predicted and that alternatives don't explain |
| 4. Minimal fix | The reproduction now passes, and the diff touches only the cause |
| 5. Regression test | A test that fails on the old code and passes on the new |

---

## 1. Reproduce

**From a failing test:** run it alone with full output.
- `./mvnw -B test -Dtest=Class#method`, `./gradlew test --tests 'Class.method' -i`
- `pytest path::test_name -x -vv --tb=long`
- `npx vitest run file -t "name"`, `npx jest file -t "name"`
- `dotnet test --filter "FullyQualifiedName~Class.Method" -v n`
- `npx playwright test file --project=chromium --retries=0 --trace=on`
- `sf apex run test --tests Class.method --target-org <sandbox-or-scratch> --result-format human --wait 30`

**From a bug report or production error:** write the smallest test that drives the code with the reported input. That test becomes the regression test in step 5.

**If it passes alone but fails in the suite:** it's order-dependent. Look for shared state: static fields, singletons, a shared database or file, mocks not reset, environment variables, time zone or locale changed by another test. Run the suite in the same order (`pytest -p no:randomly`, Jest `--runInBand`) and bisect the preceding tests.

**If it fails only in CI:** compare the environment: OS and file path separators, case-sensitive file systems, time zone (`TZ=UTC`), locale, CPU count (parallelism), tool versions, missing environment variables, network restrictions, and test data seeded differently.

**If it's intermittent:** run it in a loop (`for i in $(seq 1 30); do <cmd> || break; done`) to get a failure rate, and use the `ey-flaky-test-detector` toolkit for many runs. Typical causes: async not awaited, timeouts too tight, real clocks, random data, unordered collections compared as ordered, shared resources.

**Can't reproduce?** Stop. Record what you tried and the evidence you'd need (exact input, version, logs with a correlation ID, the environment). Don't ship a speculative fix.

## 2. Read the evidence and form a hypothesis

**Read a stack trace from the top for *what*, and find the first project frame for *where*.**
```
java.lang.NullPointerException: Cannot invoke "Customer.getTier()" because "customer" is null
    at com.acme.pricing.DiscountService.applyDiscount(DiscountService.java:57)   <-- first project frame
    at com.acme.orders.OrderService.checkout(OrderService.java:112)
    at jdk.internal.reflect...                                                     <-- framework, skip
Caused by: ...                                                                     <-- read the deepest "Caused by" too
```
The deepest `Caused by` is usually closest to the real origin. In Python, read the traceback from the bottom. In JavaScript, check whether the trace is from transpiled code and use source maps.

**Common error messages and where to look first:**

| Symptom | First suspects |
|---|---|
| Null / undefined access | Missing data from a query or API, optional field, wrong mock set-up, initialisation order |
| Assertion "expected X but was Y" | Recent logic change, boundary (`>` vs `>=`), rounding, time zone, test data changed |
| Timeout | Missing `await`, deadlock, external call without a stub, waiting for a selector that never appears |
| `ClassCastException`, `TypeError` | Wrong type from deserialisation, API contract changed |
| Works on one machine | Environment, versions, locale, time zone, file paths, data |
| Started after a dependency upgrade | Changelog of the upgraded library, transitive version conflicts |
| Apex `System.LimitException: Too many SOQL queries: 101` | SOQL inside a loop, often in a trigger handler; recursion |
| Apex `MIXED_DML_OPERATION` | Setup and non-setup objects in one transaction; use `System.runAs` in tests or async in code |
| Apex `UNABLE_TO_LOCK_ROW` | Concurrent updates to the same parent record; batch size, ordering |
| Apex `INSUFFICIENT_ACCESS` / `SecurityException` | Sharing, CRUD or FLS for the running user |
| Apex `FIELD_CUSTOM_VALIDATION_EXCEPTION` | Validation rule; test data doesn't meet it |

**Write the hypothesis down** in the form: "*The checkout fails because `findCustomer` returns null for guest users, so a guest checkout with any basket should fail the same way and a logged-in checkout should not.*" A good hypothesis predicts something you can check.

**Check recent changes before deep investigation:**
- `git log --oneline -15 -- <file>` and `git log -p -S '<suspicious identifier>'`
- `git diff main...HEAD -- <dir>`
- For a regression with a known good commit: `git bisect start <bad> <good>` then `git bisect run <test command>`.

## 3. Confirm with evidence

Choose the cheapest test that could prove the hypothesis *wrong*:
1. Vary one input at a time in the reproduction (guest vs logged-in, 99.99 vs 100.00).
2. Add a temporary assertion or log line at the suspected point, then remove it.
3. Use a debugger breakpoint and inspect state.
4. `git bisect` to find the commit that introduced it.
5. Compare against a working environment (versions, config, data).

If the evidence contradicts the hypothesis, drop it and form the next one. Keep a short log of hypotheses tried and why they were rejected: it goes in the RCA and stops others repeating them.

**Five whys, to get from symptom to cause:**
1. Why did checkout fail? `customer` was null.
2. Why was it null? `findCustomer` returns null for guests.
3. Why does that reach `applyDiscount`? The guest path was added without a branch for the discount.
4. Why wasn't it caught? No test covers guest checkout with a discount.
5. Why? The acceptance criteria didn't mention guests.
→ Root cause: missing guest branch in `OrderService.checkout`. Prevention: a test for guests; add guests to the story's criteria.

## 4. Minimal fix

- Fix the cause at the level it lives. If a method shouldn't return null, fix the method (or return `Optional`/an empty value), rather than adding null checks in every caller.
- Keep the diff small: no renames, reformatting or unrelated clean-ups. Note the clean-ups for `ey-code-optimization`.
- Preserve the public contract unless the contract itself is the bug. If it changes, list every caller.
- Look for the same pattern elsewhere (`grep -rn "findCustomer(" src/`) and either fix the identical cases in the same change or list them in the RCA.
- If the proper fix is large or risky, offer a containment fix first (a guard, a feature flag) and record the proper fix as a follow-up.

**Anti-patterns to refuse:**
- Catching and ignoring the exception.
- Adding `sleep` or retries to hide a race.
- Changing the expected value in the test to match the wrong output.
- Marking the test `@Disabled`, `skip` or `xit`.
- Increasing a timeout without knowing why it is slow.

## 5. Regression test

- Write it first (step 1 usually gives it to you), see it fail, apply the fix, see it pass. That is the evidence the fix works.
- Test the behaviour, not the implementation: "guest checkout with discount returns full price", not "findCustomer is called once".
- Cover the neighbours: the boundary next to the failing input and the equivalent case in the other branch.
- Tag it with the defect or story ID (`@Tag("DEF-123")`, `// DEF-123`, `@pytest.mark.story("DEF-123")`).
- Apex: include the bulk (200 records) case if the defect was a governor limit, and a `System.runAs` case if it was a permission error.

Then run the related tests: the regression test, the changed class's test class, and anything that imports the changed code. Hand a full run to `ey-test-execution` if shared code changed.

## Stack-specific tools

| Stack | Useful tools |
|---|---|
| Java / Spring | `-Dlogging.level.com.acme=DEBUG`, `--debug` actuator conditions report, `jstack` for hangs, IDE remote debug on `-agentlib:jdwp` |
| Python | `pytest --pdb`, `breakpoint()`, `python -X dev`, `faulthandler` for hangs, `-W error` to surface warnings |
| Node / TypeScript | `node --inspect-brk`, `vitest --inspect-brk`, `DEBUG=*`, `--trace-warnings`, source maps |
| .NET | `dotnet test --blame-hang-timeout 60s`, `dotnet-dump`, `dotnet-trace`, `ILogger` at Debug |
| Playwright | `--trace=on` then `npx playwright show-trace`, `--headed`, `PWDEBUG=1`, `page.pause()` |
| Salesforce | Debug logs (`sf apex tail log --target-org <sandbox>`), `sf apex get log`, `Limits` class output, Developer Console query plan |
