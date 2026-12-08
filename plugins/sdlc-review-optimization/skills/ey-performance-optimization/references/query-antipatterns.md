# Query and data-access anti-patterns

Each pattern: how to spot it, the fix, and how to prove the fix. Salesforce-specific variants are in [salesforce-governor-limits.md](salesforce-governor-limits.md).

## 1. N+1 queries
- **Spot:** one query for a list, then one query per row (lazy-loaded relations, a repository call inside a loop, a GraphQL resolver per field). Statement count grows with the result size.
- **Fix:**
  - JPA/Hibernate: `JOIN FETCH`, `@EntityGraph`, or `@BatchSize` / `hibernate.default_batch_fetch_size`.
  - Django: `select_related` (FK, one-to-one), `prefetch_related` (many).
  - SQLAlchemy: `selectinload` / `joinedload`.
  - EF Core: `.Include()` / `.ThenInclude()`; disable lazy loading.
  - Prisma / TypeORM / Sequelize: `include` / `relations`, or one `WHERE id IN (...)` query.
  - GraphQL: DataLoader to batch per request.
- **Prove:** count statements per request before and after; lock it in with a test (`assertNumQueries`, Hibernate statistics, a query-count assertion).

## 2. Missing or unusable index
- **Spot:** the plan shows a sequential/full scan on a large table for a selective filter; slow `ORDER BY ... LIMIT`; slow joins on foreign keys.
- **Fix:** index the filter and join columns; composite index with equality columns first, then range, then sort columns. Covering index (`INCLUDE`) for hot read paths.
- **Index killers:** a function on the column (`WHERE LOWER(email) = ?` → use a functional index or store normalised), implicit type casts (string column compared to a number), leading wildcard `LIKE '%x'`, `OR` across different columns, `!=` / `NOT IN` on low-selectivity columns.
- **Prove:** plan switches to an index scan; latency at realistic volume. Note the write cost and migration time for large tables (use `CREATE INDEX CONCURRENTLY` in PostgreSQL).

## 3. Unbounded queries
- **Spot:** `findAll()`, `SELECT ... FROM big_table` with no `LIMIT`, exports that load everything into memory, APIs without pagination.
- **Fix:** pagination (keyset/seek pagination `WHERE id > :last ORDER BY id LIMIT n` beats `OFFSET` for deep pages), streaming cursors for exports, hard caps on page size.
- **Prove:** memory and latency flat as data grows; test with 10× the current volume.

## 4. `SELECT *` and over-fetching
- **Spot:** wide rows or LOB columns fetched when two fields are used; ORM entities loaded for read-only lists.
- **Fix:** select only needed columns; DTO/projection queries; defer large columns.

## 5. Queries or writes inside loops
- **Spot:** `for (x : items) { repo.save(x); }`, per-row `INSERT`, per-row HTTP calls.
- **Fix:** batch inserts/updates (`saveAll` with JDBC batching enabled: `hibernate.jdbc.batch_size`, `order_inserts=true`), `INSERT ... VALUES (...), (...)`, `COPY` / bulk APIs, set-based `UPDATE ... WHERE id IN (...)`.

## 6. Chatty transactions and long locks
- **Spot:** a transaction wraps remote calls or user think-time; lock waits and deadlocks under load.
- **Fix:** keep transactions short; do I/O outside them; consistent lock ordering; optimistic locking for low-contention updates.

## 7. Counting and existence checks
- **Spot:** `SELECT COUNT(*)` to test existence; loading a collection to call `.size()`.
- **Fix:** `EXISTS` / `LIMIT 1`; repository `existsBy...`; maintain counters if counts are hot and approximate is fine.

## 8. Missing caching, or wrong caching
- **Spot:** the same reference data queried on every request; or a cache with no invalidation that serves stale data.
- **Fix:** cache read-mostly data with a TTL and explicit eviction on write; key caches by every input that changes the result (tenant, locale, user permissions). Bound size (LRU). Never cache per-user secured data in a shared key.

## 9. Pagination with OFFSET at depth
- **Spot:** page 1 fast, page 500 slow.
- **Fix:** keyset pagination on an indexed, unique sort key.

## 10. Stale statistics and plan regressions
- **Spot:** estimated rows wildly differ from actual rows; a query got slower without code change.
- **Fix:** `ANALYZE` (PostgreSQL), update statistics (SQL Server), check for parameter-sniffing (SQL Server) or generic plans (PostgreSQL prepared statements).

## 11. Application-side joins and filtering
- **Spot:** two queries joined in a loop in code; filtering or sorting a full result set in memory.
- **Fix:** push joins, filters, sorting and aggregation into the database.

## 12. Connection pool exhaustion
- **Spot:** latency spikes with threads waiting on the pool; `pending` connections > 0; connection leaks.
- **Fix:** close connections (try-with-resources), right-size the pool (often smaller than expected; start near `cores × 2`), shorten transactions, add leak detection in non-production.

## Review checklist
- [ ] Statement count per request is constant, not proportional to rows.
- [ ] Every query on a large table filters or joins on an indexed column.
- [ ] Every list query is paginated or bounded.
- [ ] No queries, DML or remote calls inside loops.
- [ ] Transactions contain no remote I/O.
- [ ] Caches have keys covering all inputs, a TTL or eviction, and a size bound.
