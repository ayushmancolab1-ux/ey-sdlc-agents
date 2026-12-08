# Code review checklist

Work top to bottom. Each item is a question to ask of the changed code *and* the code it touches.

## 1. Correctness and edge cases
- Does the change do what the story or PR says, for every acceptance criterion?
- Null, empty, zero, negative, maximum and unicode inputs. Off-by-one errors in loops, slices and pagination.
- Time zones, daylight saving, locale-specific parsing and formatting, and floating point used for money.
- Branches that can't be reached, or conditions that are always true or always false.
- Is state mutated where callers don't expect it (shared collections, default arguments)?

## 2. Error handling
- Are errors caught at the right level? No empty catch blocks and no `catch (Exception)` that hides bugs.
- Are resources (files, connections, streams) always released (`try-with-resources`, `using`, `with`, `finally`)?
- Do user-facing errors avoid leaking stack traces or internal identifiers?
- Do retries have limits and backoff? Are operations that are retried idempotent?

## 3. Concurrency and state
- Is shared mutable state accessed by several threads or requests without synchronisation?
- Are there check-then-act races (for example, "if not exists then insert")?
- Async code: are promises and futures awaited, and are cancellation and timeouts handled?

## 4. Security (smells; a full assessment belongs to ey-security-testing)
- Is input validated at trust boundaries? Are queries parameterised? Is output encoded?
- Are authorisation checks present on new endpoints and actions?
- Are there hardcoded secrets, tokens or connection strings?
- Is untrusted data deserialised, or are URLs fetched from user input (SSRF)?
- Salesforce: `with sharing`, CRUD/FLS enforcement, and dynamic SOQL with binds.

## 5. Performance
- Is there N+1 data access, or are queries and DML run inside loops (Salesforce governor limits)?
- Are queries or collections unbounded, with no pagination?
- Is expensive work repeated on a hot path?

## 6. Tests
- Does new logic have unit tests covering the happy path, edge cases and negative cases?
- Do the tests assert behaviour, not just that "no exception was thrown"?
- Were existing tests changed to make them pass? If so, flag it: that's a red flag unless it's justified.

## 7. Readability and design
- Do names say what things are? Are functions small, with a single responsibility?
- Is there duplication a helper should replace?
- Do comments explain *why*, not *what*? Are TODOs tracked?

## 8. Standards
- Cite rule IDs from the loaded standards packs (for example, `HCL-JAVA-012`) and project rules.
- Follow the repository's existing conventions wherever the packs don't specify.
