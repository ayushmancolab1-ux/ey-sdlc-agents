# Validation flow, sf output and findings

## What the script runs
Only these two `sf` commands, with `shell=False` and timeouts:

```bash
sf org display --target-org <ALIAS> --json
sf project deploy validate --target-org <ALIAS> (--manifest <package.xml> | --source-dir <dir>) \
   --test-level <level> [--tests A --tests B] --wait <minutes> --json
```

It never runs `sf project deploy start`, `deploy quick` or any command that changes the org. A successful validation returns a `validation_id`; a human can later run a quick deploy with it, outside this skill.

## Org safety gate
`sf org display` must succeed, and the org must be recognised as non-production:

| Signal in `result` | Kind |
|---|---|
| `isScratch: true`, `isScratchOrg: true` or a `devHubId` | scratch |
| `isSandbox: true` | sandbox |
| `instanceUrl` host ends with `.scratch.my.salesforce.com` | scratch |
| `instanceUrl` host ends with `.sandbox.my.salesforce.com` | sandbox |
| anything else (including `isSandbox: false`) | unconfirmed |

When the kind is `unconfirmed`, the script exits **2** without calling validate. Re-running with `--confirm-org-is-not-production` is allowed **only after the user explicitly confirms** the org is not production. The report then records `summary.org.confirmed_by_user: true` and an `EY-SFVAL-006` info finding.

## Secret hygiene
Before anything is printed or written, the parsed sf JSON and the final report are scrubbed recursively:
- Keys whose letters spell `accessToken`, `sessionId`, `refreshToken`, `clientSecret`, `password`, `authCode`, `sfdxAuthUrl`, `privateKey` or `token` (any case, `_`/`-` ignored) get the value `[redacted]`.
- Any string that looks like a Salesforce session ID (`00D…!…`) is replaced with `[redacted session id]`, including in error messages built from non-JSON sf output.

The report keeps only `alias`, `username`, `org_id`, `instance_url` and `kind` from the org.

## Test levels
| `--test-level` | Meaning |
|---|---|
| `RunLocalTests` (default) | All tests in the org except managed-package tests |
| `RunSpecifiedTests` | Only `--tests A,B` (required with this level); each class and trigger in the deployment needs 75% coverage from these tests |
| `NoTestRun` | No tests. Some sf CLI versions and production orgs reject it for validation; use `RunLocalTests` then |

## How sf output is parsed
`sf project deploy validate --json` returns the deploy result under `result` on success and under `data` on failure (`status: 1`, `name: FailedValidationError`). Both are read. The Metadata API returns a single object instead of a one-item list, and numbers as strings; both are handled.

| sf field | Report |
|---|---|
| `success`, `status`, `id` | `summary.success`, `summary.status`, `summary.validation_id` |
| `numberComponentsDeployed`, `numberComponentErrors` | `summary.components_deployed`, `summary.component_errors` |
| `numberTestsCompleted`, `numberTestErrors` | `summary.tests_run`, `summary.test_failures` |
| `details.componentFailures[]` | `EY-SFVAL-001` (`problemType: Warning` → severity low) with `file` and `line` |
| `details.runTestResult.failures[]` | `EY-SFVAL-002` with `stack_trace` |
| `details.runTestResult.codeCoverage[]` | `artifacts.coverage` (lowest first), `summary.coverage_percent` (covered / total lines), `EY-SFVAL-003` below 75% |
| `details.runTestResult.codeCoverageWarnings[]` | `EY-SFVAL-004` |
| top-level `message` when nothing else explains the failure | `EY-SFVAL-005` |

`summary.coverage_percent` is computed from the classes and triggers in this run's coverage results, not the org-wide figure.

## Findings
| Rule | Finding | Severity |
|---|---|---|
| EY-SFVAL-001 | Component failed validation | high |
| EY-SFVAL-002 | Apex test failed | high |
| EY-SFVAL-003 | Apex code coverage below 75% | medium |
| EY-SFVAL-004 | Code coverage warning | medium |
| EY-SFVAL-005 | Validation failed | high |
| EY-SFVAL-006 | Org not confirmed as sandbox or scratch; validated on user confirmation | info |

## Reading a failure
| Symptom | Usual cause |
|---|---|
| `Variable does not exist`, `Invalid type` | A dependency is missing from the manifest or source folder; regenerate it with **ey-sf-metadata-inventory** |
| `System.AssertException` in a test | The change broke behaviour, or the test data differs in this org |
| Coverage below 75% | Missing tests for a class or trigger in the deployment; see **ey-test-case-generation** |
| `NamedOrgNotFoundError` / exit 2 before validate | The alias is not authorised: the user runs `sf org login web --alias <ALIAS>` |
