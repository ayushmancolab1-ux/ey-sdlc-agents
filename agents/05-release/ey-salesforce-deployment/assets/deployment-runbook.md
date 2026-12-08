# Salesforce deployment runbook: <release or change name>

| Field | Value |
|---|---|
| Date prepared | YYYY-MM-DD |
| Source | <branch / commit / tag> |
| Change range | `<base>...<head>` |
| Validation target | <alias> (<sandbox / scratch / production, validation-only confirmed by user on YYYY-MM-DD>) |
| Intended deployment target | <alias or org name, deployed by a human> |
| API version | <62.0> |
| Manifest | `manifest/package.xml` (<N> members) |
| Destructive manifest | `manifest/destructiveChangesPost.xml` (<N> members, each confirmed) / none |
| Test level | <RunSpecifiedTests / RunLocalTests> |
| Validation job ID | <0Af…> |
| **Validation result** | **Succeeded / Failed** |

Credentials, session IDs and tokens are never recorded here.

## Summary
<2–4 sentences: what is being deployed, validation result, coverage headline, anything a human must do by hand.>

## Components

| Type | Member | Change | Notes |
|---|---|---|---|
| ApexClass | OrderService | Modified | Covered by OrderServiceTest |
| CustomField | Order__c.Total__c | Added | FLS in permission set Order_User |
| LightningComponentBundle | orderList | Added | Exposed on Order record page |

## Deletions (destructive changes)

| Type | Member | Confirmed by user | Data backup decision |
|---|---|---|---|
| | | | |

## Tests and coverage

| Test class | Result | Notes |
|---|---|---|
| OrderServiceTest | Pass | |

| Class / trigger | Coverage | ≥ 75%? |
|---|---|---|
| OrderService | 88% | Yes |

## Validation errors (if any)

| # | Component / test | Location | Error | Root cause | Fix |
|---|---|---|---|---|---|
| 1 | | `file:line` | | | |

## Pre-deployment steps (human)
- [ ] Confirm change record and window (owner: <role>)
- [ ] Back up data in components being changed or deleted (owner: <role>)
- [ ] Set environment-specific values (named credentials, custom settings) in the target (owner: <admin role>)
- [ ] Notify users if the release window affects them

## Deployment (human only)
The agent never runs these. Choose one:

1. **Quick deploy the validated job** (within the platform's validity window for the validation, usually 10 days, if nothing changed in the org):
   `sf project deploy quick --job-id <validation job ID> --target-org <alias>`
2. **Full deploy** (if the quick deploy window has passed):
   `sf project deploy start --manifest manifest/package.xml --target-org <alias> --test-level <level> [--tests <A> --tests <B>] [--post-destructive-changes manifest/destructiveChangesPost.xml] --wait 60`

Check the result: `sf project deploy report --job-id <deploy job ID>`.

## Post-deployment steps (human)
- [ ] Assign permission sets: <permission set → users or groups>
- [ ] Activate flows if not active by metadata: <flow names>
- [ ] Load or migrate data: <steps>
- [ ] Schedule or restart jobs: <job names>
- [ ] Smoke test: <record page loads, create an Order, LWC renders, integration call succeeds>

## Rollback
- **Code and configuration:** redeploy the previous release's metadata from tag `<previous tag>` through the same validate → human deploy process.
- **New fields or objects:** leave in place (hidden by permissions) unless they cause harm; deleting loses data.
- **Deleted components:** restore from the previous tag and recover data from backup or the recycle bin (15 days).
- **Data changes:** <reverse script or restore plan>.
- **Decision owner:** <role>. **Trigger:** <e.g. critical smoke test fails, error rate rises>.

## Open risks
- <risk, mitigation, owner>
