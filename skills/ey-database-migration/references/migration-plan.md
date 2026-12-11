# Migration plan: <story ID> <short title>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Source | <link to the data model, design or story> |
| Tool and engine | <e.g. Flyway 10 on PostgreSQL 15> |
| Largest table touched | <name, approximate row count, or "unknown"> |
| Verified locally | <commands run and result, or "not run: reason"> |

## Operations

| # | File | Operation | Risk class | Estimated lock | Rollback |
|---|---|---|---|---|---|
| 1 | `V12__add_order_status.sql` | Add nullable column `orders.status` | Safe | none | `U12__…` drops the column |
| 2 | | | | | |

Risk classes are defined in [migration-safety.md](migration-safety.md).

## Phases (expand/contract)

| Phase | Release | Schema step | Application change | Can roll back to |
|---|---|---|---|---|
| Expand | <release> | | | |
| Migrate code | | | | |
| Backfill | | | | |
| Contract | | | | |

## Backfill
- Job: <file or command>
- Batch size and pause: <values>
- Resume method: <how progress is stored>
- Verification query (should return 0 rows): `<SQL>`

## Rollback
- Per-migration rollback: <files>
- Irreversible steps and the backup or snapshot taken before them: <list or "none">

## Approval
- Destructive steps approved by: <name and date, or "not required: no destructive steps">
