# Migration safety rules

Use this table to classify every operation before you write it. When an engine isn't listed, treat the operation as **locking** until you've checked that engine's documentation.

## Risk classes
- **Safe**: additive or metadata-only. Deploy in one step.
- **Locking**: rewrites the table or blocks writes for a time that grows with table size. Use the online variant, a timeout, or a low-traffic window.
- **Destructive**: loses data or breaks code that is still running. Needs expand/contract and the human gate.

## Operation table

| Operation | PostgreSQL | MySQL 8 (InnoDB) | SQL Server | Class and safe approach |
|---|---|---|---|---|
| Add nullable column, no default | metadata only | instant | metadata only | Safe |
| Add column with constant default | metadata only (11+) | instant (8.0.12+) | metadata only (2012+ Enterprise) | Safe on these versions; locking on older ones |
| Add column with volatile default (`now()`, `uuid()`) | table rewrite | rewrite | rewrite | Locking: add nullable, backfill, then set default |
| Add NOT NULL to existing column | full scan under lock | rewrite | scan | Locking: add `CHECK (col IS NOT NULL) NOT VALID`, validate, then set NOT NULL (PG); otherwise backfill first and use a window |
| Create index | blocks writes | online by default | blocks writes | Locking: `CREATE INDEX CONCURRENTLY` (PG, outside a transaction), `ONLINE = ON` (SQL Server Enterprise) |
| Add foreign key | locks both tables | locks | locks | Locking: `NOT VALID` then `VALIDATE CONSTRAINT` (PG); `WITH NOCHECK` then check (SQL Server) |
| Add unique constraint | builds index under lock | | | Locking: build the unique index concurrently, then attach it |
| Change column type (widen, e.g. varchar(50) → varchar(100)) | usually metadata only | may rewrite | metadata only | Check the engine; treat as locking if unsure |
| Change column type (narrow or convert) | rewrite | rewrite | rewrite | Destructive: expand/contract with a new column |
| Rename column or table | instant | instant | instant | Destructive for running code: expand/contract |
| Drop column | instant | rewrite or instant | instant | Destructive: stop reading/writing it first, drop in a later release |
| Drop table | instant | instant | instant | Destructive: rename to `_deprecated_<date>` first, drop in a later release |
| Large `UPDATE` / `DELETE` | long transaction, bloat | long locks | log growth | Locking: batched backfill job, never inside the schema migration |

## Expand/contract patterns

**Rename a column** (`customer_name` → `customer_full_name`)
1. Expand: add `customer_full_name` (nullable).
2. Code release A: write both columns, read the old one.
3. Backfill: copy old to new in batches.
4. Code release B: read the new column, still write both.
5. Contract: stop writing the old column, then drop it in a later migration.

**Make a column NOT NULL**
1. Code writes a value on every insert.
2. Backfill existing NULLs in batches.
3. Add the constraint with the engine's validate-later option, then validate it.

**Change a type** follows the rename pattern with a conversion in the backfill, and a check query that compares old and new values before the contract step.

## Backfill rules
- Batch by primary key range (`WHERE id > :last AND id <= :last + :batch`), not `OFFSET`.
- Commit each batch. Record progress so a rerun resumes, and make each batch idempotent.
- Default batch size 1,000–10,000 rows with a short pause; tune it against replication lag.
- Log batches done, rows changed and duration. Provide a verification query that should return zero rows when it finishes.

## Session settings to include
- PostgreSQL: `SET lock_timeout = '5s'; SET statement_timeout = '15min';`
- MySQL: `SET SESSION lock_wait_timeout = 5;`
- SQL Server: `SET LOCK_TIMEOUT 5000;`

Use the project's values if the profile or standards set them.

## Tool notes
- **Flyway**: `V<version>__<desc>.sql`; undo scripts are `U<version>__<desc>.sql` (Teams edition) or a documented reverse script. Never change an applied `V` file.
- **Liquibase**: one change per changeSet, with `id` and `author` set, plus an explicit `<rollback>` for raw SQL changes.
- **Alembic**: fill in `downgrade()`; use `op.execute` with care and `postgresql_concurrently=True` inside an `autocommit_block()`.
- **Prisma**: review the generated SQL before applying; Prisma turns renames into drop and add unless you edit the migration.
- **EF Core**: check the generated `Up()`/`Down()`; EF also turns some renames into drop and add. Generate an idempotent script with `dotnet ef migrations script --idempotent`.
- **Rails**: use `change` only for reversible operations, otherwise `up`/`down`; `disable_ddl_transaction!` with `algorithm: :concurrently`.
