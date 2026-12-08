> **REPLACE WITH HCL OFFICIAL**: industry-default content until HCL's official guidelines are supplied.

# Salesforce Apex and LWC Standards Pack (`salesforce-apex-lwc`)

Rules for Apex classes, triggers and Lightning Web Components in Salesforce DX projects (API version 60.0 or later). Apply together with `hcl-general` and `security-owasp`. Tooling defaults: Prettier with `prettier-plugin-apex`, Salesforce Code Analyzer (PMD rules for Apex, ESLint with `@salesforce/eslint-config-lwc` for LWC) and `@salesforce/sfdx-lwc-jest` for component tests.

Cite rules by ID (for example `HCL-SF-006`). **Fix** says whether `fix` mode may apply the rule mechanically (`safe`) or must list it for a human (`manual`).

## Rule index

| ID | Rule | Severity | Category | Fix |
|---|---|---|---|---|
| HCL-SF-001 | Declare sharing on every Apex class | error | security | manual |
| HCL-SF-002 | Run SOQL and DML in user mode | error | security | manual |
| HCL-SF-003 | Strip inaccessible fields from untrusted records | warn | security | manual |
| HCL-SF-004 | Bind variables in dynamic SOQL | error | security | manual |
| HCL-SF-005 | Call out through Named Credentials | error | security | manual |
| HCL-SF-006 | No SOQL or DML inside loops | error | performance | manual |
| HCL-SF-007 | Bulkify for 200 records | error | performance | manual |
| HCL-SF-008 | Write selective, bounded queries | warn | performance | manual |
| HCL-SF-009 | One trigger per object, logic in a handler | error | structure | manual |
| HCL-SF-010 | No hardcoded IDs | error | banned-pattern | manual |
| HCL-SF-011 | Apex naming conventions | error | naming | manual |
| HCL-SF-012 | No empty catch; custom exceptions end in `Exception` | error | error-handling | manual |
| HCL-SF-013 | Return user-safe errors to LWC with `AuraHandledException` | warn | error-handling | manual |
| HCL-SF-014 | No `System.debug` in production code | warn | logging | manual |
| HCL-SF-015 | ApexDoc on public and global methods | info | docs | manual |
| HCL-SF-016 | Tests never use `SeeAllData=true` | error | testing | manual |
| HCL-SF-017 | Tests assert outcomes in bulk | error | testing | manual |
| HCL-SF-018 | Test as a restricted user with `System.runAs` | warn | testing | manual |
| HCL-SF-019 | Prefer Lightning Data Service and base components | warn | structure | manual |
| HCL-SF-020 | Never mutate `@api` properties | error | structure | manual |
| HCL-SF-021 | Query only your own template | error | banned-pattern | manual |
| HCL-SF-022 | No `innerHTML` with untrusted data | error | security | manual |
| HCL-SF-023 | LWC naming for folders and events | warn | naming | manual |
| HCL-SF-024 | Jest tests for every LWC with logic | warn | testing | manual |

## Rules

### HCL-SF-001: Declare sharing on every Apex class
- **Severity:** error · **Category:** security
- **Rationale:** Omitted sharing runs in system context depending on the caller; be explicit and justify `without sharing`.

**Bad**
```apex
public class InvoiceService { }
```
**Good**
```apex
public with sharing class InvoiceService { }
public inherited sharing class QueryUtil { }  // utility: takes the caller's sharing
```

### HCL-SF-002: Run SOQL and DML in user mode
- **Severity:** error · **Category:** security
- **Rationale:** User mode enforces object permissions, field-level security and sharing; system mode skips CRUD/FLS.

**Bad**
```apex
List<Contact> cs = [SELECT Id, Email FROM Contact WHERE AccountId = :accId];
insert newCases;
```
**Good**
```apex
List<Contact> cs = [SELECT Id, Email FROM Contact WHERE AccountId = :accId WITH USER_MODE];
insert as user newCases;  // or Database.insert(newCases, AccessLevel.USER_MODE)
```

### HCL-SF-003: Strip inaccessible fields from untrusted records
- **Severity:** warn · **Category:** security
- **Rationale:** Records built from client input may carry fields the user cannot edit; strip them instead of failing.

**Bad**
```apex
@AuraEnabled public static void save(Account acc) { update acc; }
```
**Good**
```apex
@AuraEnabled public static void save(Account acc) {
  update Security.stripInaccessible(AccessType.UPDATABLE, new List<Account>{ acc }).getRecords();
}
```

### HCL-SF-004: Bind variables in dynamic SOQL
- **Severity:** error · **Category:** security
- **Rationale:** Concatenated input enables SOQL injection; `queryWithBinds` keeps it as data.

**Bad**
```apex
Database.query('SELECT Id FROM Account WHERE Name = \'' + name + '\'');
```
**Good**
```apex
Database.queryWithBinds('SELECT Id FROM Account WHERE Name = :name',
  new Map<String, Object>{ 'name' => name }, AccessLevel.USER_MODE);
```

### HCL-SF-005: Call out through Named Credentials
- **Severity:** error · **Category:** security
- **Rationale:** Named Credentials keep endpoints and secrets out of code and per-org configurable.

**Bad**
```apex
req.setEndpoint(PAYMENTS_BASE_URL + '/v1/charges');  // host constant in code
req.setHeader('Authorization', 'Bearer ' + apiKey);      // key read from a custom setting
```
**Good**
```apex
req.setEndpoint('callout:Payments_API/v1/charges');  // auth handled by the Named Credential
```

### HCL-SF-006: No SOQL or DML inside loops
- **Severity:** error · **Category:** performance
- **Rationale:** Governor limits (100 SOQL, 150 DML per sync transaction) break on bulk loads.

**Bad**
```apex
for (Opportunity o : opps) { Account a = [SELECT Id FROM Account WHERE Id = :o.AccountId]; update a; }
```
**Good**
```apex
Map<Id, Account> accs = new Map<Id, Account>([SELECT Id FROM Account WHERE Id IN :accountIds WITH USER_MODE]);
update as user accs.values();
```

### HCL-SF-007: Bulkify for 200 records
- **Severity:** error · **Category:** performance
- **Rationale:** Triggers receive up to 200 records per chunk; code that reads `Trigger.new[0]` ignores the rest.

**Bad**
```apex
Case c = Trigger.new[0]; c.Priority = 'High';
```
**Good**
```apex
for (Case c : (List<Case>) Trigger.new) { if (c.IsEscalated) c.Priority = 'High'; }
```

### HCL-SF-008: Write selective, bounded queries
- **Severity:** warn · **Category:** performance
- **Rationale:** Non-selective queries on large objects time out; filter on indexed fields and limit rows.

**Bad**
```apex
[SELECT Id, Name FROM Lead WHERE Description LIKE '%urgent%']
```
**Good**
```apex
[SELECT Id, Name FROM Lead WHERE OwnerId = :userId AND CreatedDate = LAST_N_DAYS:30 WITH USER_MODE LIMIT 200]
```

### HCL-SF-009: One trigger per object, logic in a handler
- **Severity:** error · **Category:** structure
- **Rationale:** Several triggers on one object run in no guaranteed order; handlers are testable.

**Bad**
```apex
trigger AccountTrigger on Account (before insert) { /* 120 lines of logic */ }
```
**Good**
```apex
trigger AccountTrigger on Account (before insert, before update, after insert, after update) {
  new AccountTriggerHandler().run();
}
```

### HCL-SF-010: No hardcoded IDs
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** Record and record-type IDs differ between orgs and break on deployment.

**Bad**
```apex
acc.RecordTypeId = '012000000000AbC';
```
**Good**
```apex
acc.RecordTypeId = Schema.SObjectType.Account.getRecordTypeInfosByDeveloperName().get('Partner').getRecordTypeId();
```

### HCL-SF-011: Apex naming conventions
- **Severity:** error · **Category:** naming
- **Rationale:** PascalCase classes with a role suffix (`Service`, `Selector`, `TriggerHandler`, `Test`), camelCase methods and variables, UPPER_SNAKE constants.

**Bad**
```apex
public with sharing class account_helper { static final Integer maxRetry = 3; public void Do_Work() { } }
```
**Good**
```apex
public with sharing class AccountService { static final Integer MAX_RETRY = 3; public void mergeDuplicates() { } }
```

### HCL-SF-012: No empty catch; custom exceptions end in `Exception`
- **Severity:** error · **Category:** error-handling
- **Rationale:** Swallowed DML errors leave data half-saved; named exceptions make intent clear.

**Bad**
```apex
try { update accs; } catch (Exception e) { }
```
**Good**
```apex
public class BillingException extends Exception { }
try { update as user accs; } catch (DmlException e) { throw new BillingException('Billing update failed', e); }
```

### HCL-SF-013: Return user-safe errors to LWC with `AuraHandledException`
- **Severity:** warn · **Category:** error-handling
- **Rationale:** Other exceptions reach the client as a generic message or leak internals.

**Bad**
```apex
@AuraEnabled public static void submit(Id caseId) { CaseService.submit(caseId); }  // raw exception escapes
```
**Good**
```apex
@AuraEnabled public static void submit(Id caseId) {
  try { CaseService.submit(caseId); } catch (CaseService.SubmitException e) { throw new AuraHandledException(e.getMessage()); }
}
```

### HCL-SF-014: No `System.debug` in production code
- **Severity:** warn · **Category:** logging
- **Rationale:** Debug statements cost CPU, can leak data into logs and are not monitored; use the project's logging framework.

**Bad**
```apex
System.debug('Account payload: ' + JSON.serialize(acc));
```
**Good**
```apex
Logger.info('Account merged', acc.Id);  // project logging framework (Platform Event or custom object backed)
```

### HCL-SF-015: ApexDoc on public and global methods
- **Severity:** info · **Category:** docs
- **Rationale:** Callers in other teams and packages need the contract and the exceptions thrown.

**Bad**
```apex
public static Decimal convert(Decimal amount, String isoCode) { ... }
```
**Good**
```apex
/** @description Converts amount to the given currency at the dated rate.
 *  @throws CurrencyException when isoCode is not an active currency */
public static Decimal convert(Decimal amount, String isoCode) { ... }
```

### HCL-SF-016: Tests never use `SeeAllData=true`
- **Severity:** error · **Category:** testing
- **Rationale:** Tests that depend on org data pass in one org and fail in another; build data in `@TestSetup`.

**Bad**
```apex
@IsTest(SeeAllData=true) private class InvoiceServiceTest { }
```
**Good**
```apex
@IsTest private class InvoiceServiceTest { @TestSetup static void setup() { TestDataFactory.createAccounts(200); } }
```

### HCL-SF-017: Tests assert outcomes in bulk
- **Severity:** error · **Category:** testing
- **Rationale:** Coverage without assertions proves nothing; 200 records prove bulk safety.

**Bad**
```apex
@IsTest static void testRun() { new AccountService().mergeDuplicates(); }
```
**Good**
```apex
@IsTest static void mergeDuplicates_200Accounts_leavesOnePerDomain() {
  Test.startTest(); new AccountService().mergeDuplicates(); Test.stopTest();
  Assert.areEqual(1, [SELECT COUNT() FROM Account WHERE Website = 'acme.test'], 'duplicates should merge');
}
```

### HCL-SF-018: Test as a restricted user with `System.runAs`
- **Severity:** warn · **Category:** testing
- **Rationale:** Tests run as an admin hide sharing and FLS failures that real users hit.

**Bad**
```apex
Test.startTest(); CaseService.escalate(caseIds); Test.stopTest();  // runs as the deploying admin
```
**Good**
```apex
System.runAs(TestDataFactory.userWithPermissionSet('Support_Agent')) {
  Test.startTest(); CaseService.escalate(caseIds); Test.stopTest();
}
```

### HCL-SF-019: Prefer Lightning Data Service and base components
- **Severity:** warn · **Category:** structure
- **Rationale:** LDS caches, enforces FLS and needs no Apex; base components bring SLDS and accessibility.

**Bad**
```js
import getAccount from '@salesforce/apex/AccountController.getAccount';  // simple single-record read
```
**Good**
```js
import { getRecord } from 'lightning/uiRecordApi';
@wire(getRecord, { recordId: '$recordId', fields: [NAME_FIELD] }) account;
```

### HCL-SF-020: Never mutate `@api` properties
- **Severity:** error · **Category:** structure
- **Rationale:** Public properties belong to the parent; mutate a copy and notify the parent with an event.

**Bad**
```js
@api items; handleRemove(e) { this.items.splice(e.target.dataset.index, 1); }
```
**Good**
```js
handleRemove(e) {
  const items = this.items.filter((_, i) => i !== Number(e.target.dataset.index));
  this.dispatchEvent(new CustomEvent('itemschange', { detail: { items } }));
}
```

### HCL-SF-021: Query only your own template
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** Lightning Web Security isolates components; `document` queries break encapsulation and fail.

**Bad**
```js
document.querySelector('.amount-input').focus();
```
**Good**
```js
this.refs.amountInput.focus();  // <lightning-input lwc:ref="amountInput"> or this.template.querySelector
```

### HCL-SF-022: No `innerHTML` with untrusted data
- **Severity:** error · **Category:** security
- **Rationale:** Injecting HTML bypasses template escaping and enables XSS.

**Bad**
```js
this.template.querySelector('.note').innerHTML = this.record.Description__c;
```
**Good**
```html
<lightning-formatted-rich-text value={description}></lightning-formatted-rich-text>
```

### HCL-SF-023: LWC naming for folders and events
- **Severity:** warn · **Category:** naming
- **Rationale:** Folders are camelCase (`orderSummary` becomes `<c-order-summary>`); event names are lowercase with no hyphens and no `on` prefix.

**Bad**
```js
this.dispatchEvent(new CustomEvent('onItem-Selected'));  // folder: Order_Summary
```
**Good**
```js
this.dispatchEvent(new CustomEvent('itemselected', { detail: { id } }));  // folder: orderSummary
```

### HCL-SF-024: Jest tests for every LWC with logic
- **Severity:** warn · **Category:** testing
- **Rationale:** sfdx-lwc-jest runs locally in seconds, without an org, and mocks wire adapters.

**Bad**
```text
force-app/main/default/lwc/orderSummary/ has no __tests__ folder.
```
**Good**
```js
// lwc/orderSummary/__tests__/orderSummary.test.js
const el = createElement('c-order-summary', { is: OrderSummary }); document.body.appendChild(el);
getRecord.emit(mockRecord); await Promise.resolve();
expect(el.shadowRoot.querySelector('.total').textContent).toBe('90.00');
```
