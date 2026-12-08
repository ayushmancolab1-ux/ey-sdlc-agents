# sf CLI (v2) cheatsheet for safe validation

Commands use the unified `sf` CLI (v2). The legacy `sfdx force:*` commands are retired; translate any you find in old runbooks. Add `--json` when you need to parse results. Check flags with `sf <command> --help` if the installed version differs.

Legend: **Allowed** = the agent may run it after the org alias is confirmed. **Human only** = put it in the runbook for a person to run; the agent never runs it.

## Setup and org identity

| Purpose | Command | Status |
|---|---|---|
| CLI version and plugins | `sf --version`, `sf plugins` | Allowed |
| List authorised orgs and aliases | `sf org list` | Allowed (table output shows no tokens) |
| Log in to an org | `sf org login web --alias <alias> --instance-url <login or My Domain URL>` | Human only (interactive, the user's credentials) |
| Set a default org for the project | `sf config set target-org <alias>` | Allowed only if the user asks |
| Show org details | `sf org display --target-org <alias>` | Avoid: the output includes the access token. Use the query below |

### Identify the org safely
Run a SOQL query on the `Organization` object; it returns no credentials:

```bash
sf data query --target-org <alias> --json \
  --query "SELECT Id, Name, IsSandbox, OrganizationType, InstanceName, TrialExpirationDate FROM Organization"
```

| Result | Org kind | What to do |
|---|---|---|
| `IsSandbox = true` | Sandbox | Proceed with validation |
| Listed under scratch orgs in `sf org list`, or `TrialExpirationDate` set on a Developer Edition | Scratch org | Proceed with validation |
| `IsSandbox = false` and not a scratch org | **Production** (or a Developer Edition used like one) | Stop. Ask the user to confirm explicitly that they want a validation-only run against this org |

If you ever must read `sf org display --json`, extract only safe fields and never echo the rest, for example:
`sf org display --target-org <alias> --json | jq '{alias: .result.alias, username: .result.username, instanceUrl: .result.instanceUrl}'`.

## Inventory and manifest

| Purpose | Command | Status |
|---|---|---|
| Changed source files | `git diff --name-status <base>...HEAD -- force-app/` | Allowed |
| Manifest from source paths | `sf project generate manifest --source-dir force-app/main/default/classes/OrderService.cls --source-dir force-app/main/default/lwc/orderList --output-dir manifest` | Allowed |
| Manifest from named members | `sf project generate manifest --metadata ApexClass:OrderService --metadata CustomField:Order__c.Total__c --output-dir manifest` | Allowed |
| Manifest for a whole package directory | `sf project generate manifest --source-dir force-app --output-dir manifest` | Allowed (review: it includes everything) |
| Destructive manifest (post) | `sf project generate manifest --metadata ApexClass:OldHelper --type post --output-dir manifest` | Allowed only after the user confirms each deletion |
| Set API version in manifest | add `--api-version 62.0` | Allowed |
| List metadata types in an org | `sf org list metadata-types --target-org <alias>` | Allowed |
| List members of a type in an org | `sf org list metadata --metadata-type ApexClass --target-org <alias>` | Allowed |
| Preview a source-tracked deploy | `sf project deploy preview --target-org <alias>` | Allowed (scratch or source-tracked sandbox) |

`--type` values for `generate manifest`: `package` (default), `pre` (destructiveChangesPre.xml), `post` (destructiveChangesPost.xml), `destroy` (destructiveChanges.xml).

## Validation (check-only)

```bash
sf project deploy validate \
  --manifest manifest/package.xml \
  --target-org <alias> \
  --test-level RunSpecifiedTests \
  --tests OrderServiceTest --tests OrderTriggerTest \
  --wait 60 \
  --junit --coverage-formatters json-summary --results-dir .ey-agents/reports/sf-validate \
  --json
```

| Flag | Notes |
|---|---|
| `--manifest` / `--source-dir` / `--metadata` | Pick one way to define the scope |
| `--test-level` | `RunSpecifiedTests`, `RunLocalTests` (default), `RunAllTestsInOrg`. Validation always runs tests |
| `--tests` | Repeat per class (or comma-separated); only with `RunSpecifiedTests` |
| `--wait` | Minutes to wait; on timeout the job continues in the org |
| `--async` | Return the job ID immediately |
| `--pre-destructive-changes` / `--post-destructive-changes` | Validate deletions with the deploy (confirmed by the user) |
| `--ignore-warnings` | Don't use by default; warnings often explain a later failure |

Alternative check-only form: `sf project deploy start --dry-run --manifest manifest/package.xml --target-org <alias> --test-level RunLocalTests --wait 60`. A dry run validates but does **not** create a job that can be quick-deployed; prefer `deploy validate`.

| Purpose | Command | Status |
|---|---|---|
| Result of a validation (or after timeout) | `sf project deploy report --job-id <id>` or `--use-most-recent` | Allowed |
| Re-attach to a running validation | `sf project deploy resume --job-id <id>` | Allowed only for a validation job |
| Cancel a running validation | `sf project deploy cancel --job-id <id>` | Allowed (own validation) |

## Apex tests

| Purpose | Command | Status |
|---|---|---|
| Run specific tests with coverage | `sf apex run test --target-org <alias> --tests OrderServiceTest --code-coverage --result-format human --wait 10` | Allowed (sandbox or scratch; tests roll back their data) |
| Run a suite or local tests | `--suite-names Regression` / `--test-level RunLocalTests` | Allowed (sandbox or scratch) |
| Detailed per-method coverage | add `--detailed-coverage --output-dir .ey-agents/reports/apex-tests` | Allowed |
| Fetch an async run result | `sf apex get test --test-run-id <id> --code-coverage` | Allowed |
| Read debug logs | `sf apex list log --target-org <alias>`, `sf apex get log --log-id <id>` | Allowed; never paste customer data from logs |

## Human only (never run by the agent)

| Command | Why |
|---|---|
| `sf project deploy start` (without `--dry-run`) | Changes the org |
| `sf project deploy quick --job-id <validated id>` | Deploys a validated job |
| `sf project deploy resume` of a real deploy | Continues a change to the org |
| `sf project retrieve start` into `force-app/` | Overwrites local source; if needed, a human runs it, or use `--output-dir` to a scratch folder |
| `sf apex run --file script.apex` | Anonymous Apex can change data |
| `sf data` create, update, delete, upsert or import commands | Changes data |
| `sf org delete scratch`, `sf org delete sandbox`, `sf org create sandbox` | Destroys or provisions orgs |
| `sf org display --verbose`, `sf org open --url-only` | Prints tokens or a logged-in URL |

## Exit codes and JSON
- `--json` output has `status` (0 success, non-zero failure) and `result`. For deploys, read `result.status` (`Succeeded`, `Failed`, `SucceededPartial`, `Canceled`), `result.id` (job ID), `result.details.componentFailures[]` (`componentType`, `fullName`, `fileName`, `lineNumber`, `problem`) and `result.details.runTestResult` (`failures[]`, `codeCoverage[]`, `codeCoverageWarnings[]`).
- Strip any field named like `accessToken`, `sessionId`, `authCode`, `refreshToken` or `sfdxAuthUrl` before showing JSON to the user.
