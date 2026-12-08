# Apex, LWC and metadata deployment pitfalls

Use this before validating (to prevent failures) and after (to explain them). Error texts vary by release; match on the key phrase.

## 1. Missing dependencies

| Symptom (error contains) | Cause | Fix |
|---|---|---|
| `No such column 'X__c' on entity 'Y'` | Apex or SOQL references a field not in the target and not in the manifest | Add `CustomField:Y.X__c` to the manifest, or deploy the field first |
| `Invalid type: SomeClass` / `Variable does not exist` | A class, inner class or custom object missing from target and manifest | Add the class or object; check spelling and namespace prefix |
| `Dependent class is invalid and needs recompilation` | A class the change depends on fails to compile in the target | Fix or include the dependency; read the nested error for the real cause |
| `In field: field - no CustomField named Y.X__c found` | Layout, record type, list view or permission set references a missing field | Include the field, or remove the reference from the component |
| `Cannot find Lightning Component Bundle` / `LWC module not found: c/child` | A child component imported in JS or used as `<c-child>` isn't deployed | Add `LightningComponentBundle:child` |
| `@salesforce/apex/Class.method` cannot be found | Apex method not in target, not `@AuraEnabled`, or class not deployed | Deploy the class; mark the method `@AuraEnabled` (and `cacheable=true` if used with `@wire`) |
| `@salesforce/label/c.X` or `@salesforce/resourceUrl/X` not found | Custom label or static resource missing | Add `CustomLabel:X` (labels live in `CustomLabels`) or `StaticResource:X` |
| Managed package type not found (`ns__Obj__c`) | Package not installed in the target, or different version | Install the package version in the target first |

Tip: search the whole `force-app/` tree for every new API name; references often sit in XML (flows, layouts, flexipages, permission sets) rather than code.

## 2. Test and coverage failures

| Symptom | Cause | Fix |
|---|---|---|
| Coverage under 75% for a class or trigger in the deployment (with `RunSpecifiedTests`) | The specified tests don't cover the changed class enough | Add the right test classes to `--tests`, or improve tests |
| Org-wide average coverage under 75% (with `RunLocalTests`) | Existing low coverage in the target or the change | Raise coverage; report the lowest classes |
| Trigger with 0% coverage | No test fires the trigger | Add a test that performs the DML that fires it |
| `System.QueryException: List has no rows` in a test | Test relies on org data (`SeeAllData` off by default) | Create test data in `@TestSetup`; never use `SeeAllData=true` |
| `FIELD_CUSTOM_VALIDATION_EXCEPTION` / `REQUIRED_FIELD_MISSING` in tests | Target org has validation rules, required fields or duplicate rules the source didn't | Build test data that satisfies target rules; use a test data factory |
| `MIXED_DML_OPERATION` | Test inserts setup objects (User, Group, PermissionSetAssignment) and business records in one context | Wrap setup DML in `System.runAs(...)` |
| `Methods defined as TestMethod do not support Web service callouts` | Test triggers a callout without a mock | `Test.setMock(HttpCalloutMock.class, ...)` |
| Hardcoded record IDs fail | IDs differ per org | Query by developer name or external ID; use Custom Metadata |
| Tests pass in sandbox, fail in production validation | Production runs more tests, has more data, automation or validation rules | Validate with `RunLocalTests` against a full-copy or partial sandbox first |
| Flaky tests (timing, ordering) | Reliance on `System.now()`, record order, async completion | Use `Test.startTest()/stopTest()` to force async completion; `ORDER BY` in queries |

## 3. Apex compile and API version

- `sourceApiVersion` in `sfdx-project.json`, each `*-meta.xml` `<apiVersion>`, and the manifest `<version>` should agree with what the target org supports. A class saved at a newer API version than the target fails.
- Changing a `global` method signature in a managed or unlocked package is blocked once released.
- Changing a field type can fail when data exists or other components reference it (formula, roll-up summary, external ID). Plan a new field and migration instead.

## 4. Profiles, permission sets and sharing

- Deploying a **profile** sets permissions only for components in the same deployment, but it can still overwrite those silently. Prefer **permission sets** and permission set groups; deploy profiles only on purpose.
- New fields and objects need field-level security and object permissions in a permission set, or users (and some tests running as other users) won't see them.
- Sharing rule and org-wide default changes can trigger long recalculations; schedule them and note it in the runbook.

## 5. Flows and automation

- Deploying a Flow creates a new version. Its activation follows the flow metadata status; check `<status>Active</status>` deliberately and note it in the runbook.
- Flows referencing fields, record types or Apex actions need those deployed first or together.
- Record-triggered flows and triggers on the same object share limits; a deploy that adds automation can make existing tests fail on CPU or SOQL limits (see **ey-performance-optimization**).

## 6. LWC specifics

- Every bundle needs `<name>.js-meta.xml` with `apiVersion`, and `isExposed` plus `targets` if used in App Builder or Experience Cloud. Removing a target that a page still uses fails.
- Component names are camelCase in folders and kebab-case in markup (`orderList` → `<c-order-list>`).
- `@wire` with an Apex method requires `@AuraEnabled(cacheable=true)`.
- Jest tests (`sfdx-lwc-jest`) run locally only; they don't count toward Apex coverage.
- Lightning Locker / Lightning Web Security restrictions differ by org setting; validate in an org with the same setting as production.

## 7. Destructive changes

- Use `destructiveChangesPost.xml` (delete after deploy) when the new code stops referencing the component; `destructiveChangesPre.xml` when the component blocks the deployment.
- A component referenced anywhere (Apex, flows, layouts, reports, permission sets) can't be deleted; remove references first.
- Deleted fields go to the recycle bin for 15 days and still count against limits; `--purge-on-delete` is irreversible, so it is human-only.
- Data in deleted fields and objects is lost. Each deletion needs explicit human confirmation and a data backup decision in the runbook.

## 8. Manual steps that metadata deploys don't cover

List these in the runbook with an owner:
- Permission set assignments to users, and queue or public group membership.
- Named credential secrets and external credential principals, auth providers, connected app consumer secrets (set by an admin in the target; never in source).
- Remote site settings or CSP trusted sites if not in source.
- Custom setting and Custom Metadata **data** values that differ by environment.
- Data loads, record migrations and post-deploy scripts.
- Scheduled jobs (`System.schedule`) and batch jobs that need starting or stopping.
- Email deliverability, org-wide email addresses, sandbox-specific integrations to repoint.

## 9. Before you validate: quick checklist

- [ ] Org alias confirmed with the user; org kind identified without printing credentials.
- [ ] Manifest contains only intended members; no accidental `*` wildcards.
- [ ] Every new field, object, label, static resource and child component referenced is in the manifest or the target.
- [ ] Each changed Apex class and trigger has a test class listed in `--tests`.
- [ ] API versions consistent.
- [ ] Profiles excluded unless intended; permission sets include FLS for new fields.
- [ ] Destructive changes confirmed per component, or none.
- [ ] Manual pre/post steps captured.
