# Salesforce governor limits and fixes

Limits are per transaction and enforced by the platform; exceeding one throws an uncatchable `System.LimitException` and rolls back the transaction. Values below are the long-standing defaults; confirm them in the Apex Developer Guide section "Execution Governors and Limits" for the org's API version before quoting them in a report.

## Per-transaction limits (most common)

| Limit | Synchronous | Asynchronous |
|---|---|---|
| SOQL queries issued | 100 | 200 |
| Records retrieved by SOQL | 50,000 | 50,000 |
| Records via `Database.getQueryLocator` | 10,000 | 10,000 (Batch `start` can return up to 50 million) |
| SOSL queries | 20 | 20 |
| DML statements (incl. `EventBus.publish`, `Database.*` calls) | 150 | 150 |
| Records processed by DML | 10,000 | 10,000 |
| CPU time | 10,000 ms | 60,000 ms |
| Heap size | 6 MB | 12 MB |
| Callouts (HTTP / web service) | 100 | 100 |
| Cumulative callout timeout | 120 s | 120 s |
| `@future` calls | 50 | 0 in future/batch (a Queueable may still enqueue 1) |
| `System.enqueueJob` | 50 | 1 |
| `Messaging.sendEmail` invocations | 10 | 10 |
| Trigger stack depth (recursion) | 16 | 16 |

Other ceilings to know: a trigger receives records in chunks of 200; Batch Apex `scope` defaults to 200 (max 2,000); five batch jobs can be queued or active at once (more wait in the Flex Queue). Managed-package namespaces have their own SOQL/DML counters for certified packages.

## Measuring
- End of every debug log: `LIMIT_USAGE_FOR_NS` shows each counter used vs allowed.
- In code: `Limits.getQueries()` vs `Limits.getLimitQueries()`, `Limits.getDmlStatements()`, `Limits.getDmlRows()`, `Limits.getCpuTime()`, `Limits.getHeapSize()`.
- In tests: insert 200 records between `Test.startTest()` and `Test.stopTest()` (the block gets a fresh set of limits), then assert on `Limits` values captured inside.

## Error → cause → fix

| Error | Usual cause | Fix |
|---|---|---|
| `Too many SOQL queries: 101` | SOQL inside a `for` loop, or per-record calls into a service that queries | Collect IDs into a `Set<Id>`, query once with `WHERE Id IN :ids`, build a `Map<Id, SObject>` |
| `Too many DML statements: 151` | `insert`/`update` inside a loop | Collect records in a `List`, one DML after the loop |
| `Too many DML rows: 10001` | Large updates in one transaction | Batch Apex or Queueable chain with a sensible scope |
| `Too many query rows: 50001` | Unbounded SOQL on a big object | Selective `WHERE`, `LIMIT`, aggregate queries, or Batch Apex with `QueryLocator` |
| `Apex CPU time limit exceeded` | Nested loops over large collections, heavy string building, repeated describe calls, recursive triggers, too many Flow/Process automations on the object | Maps instead of nested loops, cache describe results in static variables, recursion guard, consolidate automations, move work to async |
| `Apex heap size too large` | Loading large result sets or blobs into memory | SOQL `for` loop (`for (List<Account> chunk : [SELECT ...])`) to process 200 at a time; select fewer fields; clear references |
| `Non-selective query against large object type` | Filter on a non-indexed field on an object with > 200,000 records in a trigger context | Filter on indexed fields (Id, Name, OwnerId, CreatedDate, SystemModstamp, RecordType, lookups, External IDs, unique fields), add a custom index via Salesforce Support, avoid `!=`, `NOT IN`, leading `%` |
| `Maximum trigger depth exceeded` | Trigger updates records that re-fire the trigger | Static recursion guard keyed by record Id; move logic to `before` triggers where possible |
| `Too many future calls: 51` | `@future` called per record | One future call with a `Set<Id>`, or a Queueable |
| `UNABLE_TO_LOCK_ROW` | Parallel jobs updating the same parent (data skew) | Order updates, smaller batch scope, avoid > 10,000 children under one parent or one owner |
| `You have uncommitted work pending` | DML before a callout in the same transaction | Do callouts first, or move the callout to a Queueable with `Database.AllowsCallouts` |

## Bulkification patterns

```apex
// Before: one query per record (fails at 101 records)
for (Opportunity opp : Trigger.new) {
    Account acc = [SELECT Id, Tier__c FROM Account WHERE Id = :opp.AccountId];
    opp.Discount__c = acc.Tier__c == 'Gold' ? 10 : 0;
}

// After: one query for the whole chunk
Set<Id> accountIds = new Set<Id>();
for (Opportunity opp : Trigger.new) { accountIds.add(opp.AccountId); }
Map<Id, Account> accounts = new Map<Id, Account>(
    [SELECT Id, Tier__c FROM Account WHERE Id IN :accountIds]);
for (Opportunity opp : Trigger.new) {
    Account acc = accounts.get(opp.AccountId);
    opp.Discount__c = (acc != null && acc.Tier__c == 'Gold') ? 10 : 0;
}
```

- One trigger per object, delegating to a handler class; handlers take lists, never single records.
- Prefer `before` triggers to set fields on the triggering records (no extra DML).
- Query child records with a sub-query (`SELECT Id, (SELECT Id FROM Contacts) FROM Account WHERE Id IN :ids`) instead of a query per parent.
- Use aggregate SOQL (`COUNT()`, `SUM()`, `GROUP BY`) instead of loading rows to count them.
- Cache `Schema.describeSObjects` and Custom Metadata lookups in static variables for the transaction.
- Use `Database.update(records, false)` to allow partial success where the business rule allows it, and log failures.

## Choosing async

| Need | Use |
|---|---|
| Fire-and-forget, simple parameters, callout | Queueable (`implements Queueable, Database.AllowsCallouts`); prefer it over `@future` |
| Process millions of records | Batch Apex (`Database.Batchable`, `QueryLocator`) |
| Run on a schedule | Schedulable that starts a Batch or Queueable |
| Decouple and fan out events | Platform Events (publishing counts as DML) |

Async changes semantics: the user gets no synchronous error, so add error logging and, where needed, a status field or notification.

## LWC and UI performance
- Use Lightning Data Service (`getRecord`, `lightning-record-form`) for single records: it caches and shares data.
- Mark read-only Apex methods `@AuraEnabled(cacheable=true)`; they can then be cached client-side.
- Avoid imperative Apex calls in `renderedCallback` (it runs on every render); guard with a flag.
- Paginate or lazy-load large `lightning-datatable` data (`enable-infinite-loading`).
- Keep payloads small: return only the fields the component shows.

## Flow and automation
Record-triggered Flows, Process Builder (retired) and Apex triggers on the same object all share the transaction's limits. List every automation on the object (Setup, Object Manager, Flow Triggers and Triggers) when hunting a CPU or SOQL limit; a fix in Apex may be undone by a Flow doing per-record lookups.
