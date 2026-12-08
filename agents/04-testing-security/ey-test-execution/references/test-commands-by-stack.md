# Test commands by stack

Detect in this order: the profile's `testing` block → the CI pipeline file → build files → existing test file names. Prefer the project's wrapper scripts (`./mvnw`, `./gradlew`, `npm run test`) over global tools, because they pin the right versions.

Write all machine output to one run folder, here `$RUN=.ey-agents/reports/test-runs/<YYYYMMDD-HHMM>`.

## Detection table

| Evidence | Runner | Unit | Integration / E2E |
|---|---|---|---|
| `pom.xml` | Maven (Surefire, Failsafe, JaCoCo) | `./mvnw test` | `./mvnw verify` |
| `build.gradle(.kts)` | Gradle (JaCoCo) | `./gradlew test` | `./gradlew integrationTest` or `check` |
| `*.csproj` / `*.sln` | dotnet test (xUnit, NUnit, MSTest) | `dotnet test` | `dotnet test --filter Category=Integration` |
| `package.json` with `jest` | Jest | `npx jest` | |
| `package.json` with `vitest` | Vitest | `npx vitest run` | |
| `pnpm-lock.yaml` | pnpm | `pnpm test` / `pnpm vitest run` | |
| `playwright.config.*` | Playwright | | `npx playwright test` |
| `pyproject.toml` / `pytest.ini` / `tests/test_*.py` | pytest | `pytest` | `pytest -m integration` |
| `sfdx-project.json` | Salesforce CLI | `sf apex run test` | LWC Jest: `npm run test:unit` |

Check `package.json` `scripts` first: if `test` already wraps the runner with flags, run `npm test -- <extra flags>` rather than calling the runner directly.

## Java: Maven
```bash
# All unit tests, JUnit XML in target/surefire-reports/*.xml by default
./mvnw -B test
# One class / method / story tag
./mvnw -B test -Dtest=OrderServiceTest
./mvnw -B test -Dtest='OrderServiceTest#applyDiscount*'
./mvnw -B test -Dgroups=STORY-12
# Unit + integration (Failsafe: target/failsafe-reports/*.xml) + JaCoCo report
./mvnw -B verify
# Coverage report (needs jacoco-maven-plugin in the pom): target/site/jacoco/jacoco.xml
./mvnw -B test jacoco:report
```
- `-B` (batch mode) keeps logs clean. Add `-DfailIfNoTests=false` (or `-Dsurefire.failIfNoSpecifiedTests=false`) when filtering a multi-module build.
- Multi-module: `-pl module-a -am` runs one module with what it depends on.
- If JaCoCo isn't configured, report coverage as "not configured" rather than adding the plugin silently.

## Java / Kotlin: Gradle
```bash
./gradlew test                          # XML: build/test-results/test/*.xml
./gradlew test --tests 'com.acme.OrderServiceTest'
./gradlew test --tests '*OrderService*' -i
./gradlew test jacocoTestReport         # build/reports/jacoco/test/jacocoTestReport.xml (enable xml.required)
./gradlew test --rerun-tasks            # force a run when Gradle says UP-TO-DATE
```
- Gradle caches test results. If it reports `UP-TO-DATE`, nothing ran: use `--rerun-tasks` (or `cleanTest test`) before claiming a pass.
- Story tags: `useJUnitPlatform { includeTags 'STORY-12' }` in the build, or a `-PincludeTags` property if the project defines one.

## .NET: dotnet test
```bash
dotnet test --logger "junit;LogFilePath=$RUN/{assembly}.junit.xml"   # needs JunitXml.TestLogger package
dotnet test --logger "trx;LogFileName=results.trx" --results-directory $RUN   # built in; TRX format
dotnet test --filter "FullyQualifiedName~OrderService"
dotnet test --filter "Story=STORY-12"                # xUnit [Trait("Story","STORY-12")]
dotnet test --filter "TestCategory=STORY-12"         # NUnit [Category] / MSTest
dotnet test --collect:"XPlat Code Coverage" --results-directory $RUN  # Cobertura via coverlet.collector
```
- If the JUnit logger isn't installed, use TRX (built in) and parse it: `UnitTestResult/@outcome`, `Output/ErrorInfo/Message` and `StackTrace`.
- Coverage lands in `$RUN/<guid>/coverage.cobertura.xml`.

## JavaScript / TypeScript: Jest
```bash
npx jest --ci --reporters=default --reporters=jest-junit          # junit.xml; set JEST_JUNIT_OUTPUT_DIR=$RUN
npx jest --ci --json --outputFile=$RUN/jest.json                   # no extra package needed
npx jest --ci --coverage --coverageReporters=lcov --coverageReporters=json-summary --coverageDirectory=$RUN/coverage
npx jest src/cart                                                  # path pattern
npx jest -t "STORY-12"                                             # test name pattern
npx jest --findRelatedTests src/cart/cart.ts                       # tests that import a file
```
- `--ci` stops snapshots being written silently. Never pass `-u` / `--updateSnapshot` to get a pass.

## JavaScript / TypeScript: Vitest
```bash
npx vitest run --reporter=default --reporter=junit --outputFile.junit=$RUN/junit.xml
npx vitest run --coverage --coverage.reporter=lcov --coverage.reporter=json-summary --coverage.reportsDirectory=$RUN/coverage
npx vitest run src/cart -t "STORY-12"
npx vitest related src/cart/cart.ts --run
```
- Always pass `run`: plain `vitest` starts watch mode and never exits.
- Coverage needs `@vitest/coverage-v8` (or `-istanbul`). If it's missing, report "coverage provider not installed".

## pnpm / yarn workspaces
```bash
pnpm -r test                                  # every workspace package
pnpm --filter @acme/cart test -- --coverage   # one package; args after -- go to the runner
yarn workspace @acme/cart test
```

## Python: pytest
```bash
pytest --junitxml=$RUN/junit.xml -q
pytest --junitxml=$RUN/junit.xml --cov=src --cov-branch --cov-report=xml:$RUN/coverage.xml --cov-report=term-missing
pytest tests/test_orders.py::test_apply_discount -q
pytest -m "story" -k "discount"           # marker plus keyword
pytest -p no:randomly                     # if pytest-randomly is installed and you need a stable order to compare
pytest --lf                               # rerun only last failures
```
- `--cov` needs `pytest-cov`. Without it, run `coverage run -m pytest` and `coverage xml` if `coverage` is installed.
- Use the project's environment (`uv run pytest`, `poetry run pytest`, `.venv/bin/pytest`, `tox -e py312`), not the global interpreter.

## Playwright (end-to-end)
```bash
npx playwright test --reporter=list,junit         # set PLAYWRIGHT_JUNIT_OUTPUT_NAME=$RUN/e2e-junit.xml
npx playwright test --reporter=json > $RUN/e2e.json
npx playwright test tests/checkout.spec.ts --project=chromium
npx playwright test --grep @STORY-12
npx playwright test --retries=0                   # see real first-attempt results
npx playwright show-report                        # local HTML report, includes traces
```
- Check `baseURL` in `playwright.config.*` and any `BASE_URL` variable. It must point at a local, preview or test environment, never production.
- Results with `"status": "flaky"` (failed, then passed on retry) are suspected flaky tests: report them as such, not as passes.
- Playwright does not report code coverage by default; say so.

## Salesforce: Apex tests
```bash
# Confirm the org first: must be a scratch org or sandbox
sf org display --target-org <alias> --json        # check "isScratch", or "isSandbox"/instance type; never print accessToken

sf apex run test --target-org <alias> --class-names OrderServiceTest --result-format junit \
  --output-dir $RUN --code-coverage --wait 30
sf apex run test --target-org <alias> --tests OrderServiceTest.applyDiscount_atThreshold --result-format junit --output-dir $RUN --wait 30
sf apex run test --target-org <alias> --test-level RunLocalTests --code-coverage --result-format junit --output-dir $RUN --wait 60
sf apex run test --target-org <alias> --suite-names Regression --result-format json --output-dir $RUN --wait 60

# LWC Jest (local, no org)
npm run test:unit -- --coverage                    # sfdx-lwc-jest
```
- `--output-dir` writes `test-result-<id>-junit.xml`, `test-result.json` and, with `--code-coverage`, `test-result-codecoverage.json`.
- Apex coverage: overall org coverage must be ≥ 75% for deployment. Report per-class coverage for the classes in scope, and flag any below the profile threshold.
- If the run is asynchronous and times out, resume with `sf apex get test --test-run-id <id> --target-org <alias>`.
- Never run against an org whose alias or instance suggests production (`prod`, `production`, `login.salesforce.com` without sandbox). If unsure, stop and ask.

## Reading JUnit XML
```xml
<testsuite name="OrderServiceTest" tests="12" failures="1" errors="0" skipped="1" time="0.84">
  <testcase classname="com.acme.OrderServiceTest" name="applyDiscount_atThreshold" time="0.02">
    <failure message="expected: 90.00 but was: 100.00" type="org.opentest4j.AssertionFailedError">
      at com.acme.OrderService.applyDiscount(OrderService.java:57)
      at com.acme.OrderServiceTest.applyDiscount_atThreshold(OrderServiceTest.java:31)
    </failure>
  </testcase>
  <testcase classname="…" name="…"><skipped/></testcase>
</testsuite>
```
- **failure** = an assertion didn't hold. **error** = an unexpected exception (setup, NPE, timeout, compile).
- `file:line`: take the first stack frame inside the project's source (`src/`, `force-app/`), not framework frames. Also give the test's own line.
- Sum across all suites and files. Some runners wrap suites in `<testsuites>`; some write one file per class.

## Coverage files at a glance

| Runner | Format | Typical path |
|---|---|---|
| Maven / Gradle (JaCoCo) | JaCoCo XML | `target/site/jacoco/jacoco.xml`, `build/reports/jacoco/test/jacocoTestReport.xml` |
| pytest-cov | Cobertura XML | `coverage.xml` |
| Jest / Vitest | LCOV + Istanbul JSON summary | `coverage/lcov.info`, `coverage/coverage-summary.json` |
| dotnet (coverlet) | Cobertura XML | `TestResults/<guid>/coverage.cobertura.xml` |
| sf apex | Apex coverage JSON | `test-result-codecoverage.json` |

All of these formats are accepted by `ey-coverage-gap-report`.

## Common blockers and what to report

| Symptom | Likely cause | Report as |
|---|---|---|
| `Tests run: 0` / "No tests found" | Wrong filter, or tests named outside the runner's pattern | Blocked: filter or naming mismatch |
| `UP-TO-DATE` (Gradle) | Cached result, nothing ran | Rerun with `--rerun-tasks` |
| Compilation error | Code or tests don't build | Fail: compile error, `file:line` |
| `ECONNREFUSED`, container not starting | Service or Docker not running | Blocked: environment |
| Missing env var or config | `.env.test` not present | Blocked: list the variable names, never their values |
| `INVALID_SESSION_ID`, org not found | Salesforce auth expired | Blocked: ask the user to re-authenticate |
