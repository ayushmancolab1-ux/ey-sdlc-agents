# Apex & LWC built-in rules

This table mirrors the `RULES` table in `scripts/apex_scan.py`. The script is the source of truth; a test checks that the two match. The built-in rules run when Salesforce Code Analyzer is not installed, or with `--engine builtin`.

| Rule | Detects | Severity | Confidence | Files |
|---|---|---|---|---|
| EY-APEX-001 | SOQL query inside a loop | high | high | `.cls`, `.trigger` |
| EY-APEX-002 | DML statement inside a loop | high | high | `.cls`, `.trigger` |
| EY-APEX-003 | Hardcoded Salesforce record ID | medium | medium | `.cls`, `.trigger` |
| EY-APEX-004 | Class without a sharing declaration | medium | high | `.cls` (non-test) |
| EY-APEX-005 | Possible SOQL injection in dynamic query | high | medium | `.cls`, `.trigger` |
| EY-APEX-006 | SOQL without CRUD/FLS enforcement | low | low | `.cls` (non-test) |
| EY-APEX-007 | Test class without assertions | medium | high | `@isTest` classes |
| EY-APEX-008 | Test uses SeeAllData=true | medium | high | `.cls` |
| EY-APEX-009 | Unsafe DOM manipulation in LWC | high | medium | `lwc/**/*.js` |
| EY-APEX-010 | eval or Function constructor in LWC | high | high | `lwc/**/*.js` |

## How matching works
Comments are removed and string contents are blanked before matching, so code in comments and keywords inside string literals do not fire. Line numbers are kept.

- **EY-APEX-001 / 002**: a loop body is the `{…}` block (or the single statement) after `for (…)`, `while (…)` or `do`. Inline SOQL (`[SELECT …]`, `[FIND …]`), `Database.query/queryWithBinds/countQuery/getQueryLocator`, `Search.query`, DML statements (`insert`, `update`, `upsert`, `delete`, `undelete`, `merge`) and `Database.insert/update/…` calls inside that body are reported. A SOQL for-loop header (`for (Account a : [SELECT …])`) is **not** reported: it is the bulk-safe pattern. Loops in called methods are not followed.
- **EY-APEX-003**: a single-quoted 15- or 18-character literal shaped like a record ID: a 3-character key prefix, a 2-character pod identifier, then at least three `0`s (for example `001` + `5g` + `000…`).
- **EY-APEX-004**: the first top-level `class` declaration has no `with sharing`, `without sharing` or `inherited sharing`. Interfaces, enums and `@isTest` classes are skipped. Inner classes inherit the outer setting and are not checked.
- **EY-APEX-005**: the first argument of `Database.query`, `Database.countQuery`, `Database.getQueryLocator` or `Search.query` is built with `+` (directly, or through an earlier `q = … + …` / `q += …` assignment in the same file) and `String.escapeSingleQuotes` does not appear in those expressions. `Database.queryWithBinds` is the safe form and is never reported.
- **EY-APEX-006** (low confidence): inline SOQL or a dynamic query in a non-test class without `WITH USER_MODE`, `WITH SECURITY_ENFORCED` or `AccessLevel.USER_MODE`. The whole file is skipped when it calls `Security.stripInaccessible`. Classes that intentionally run in system mode (for example, aggregate jobs) are expected false positives; confirm the intent before changing them.
- **EY-APEX-007**: an `@isTest` class with at least one test method (`@isTest` method or `testMethod`) and no `System.assert…` or `Assert.…` call anywhere in the file. `@isTest` utility classes without test methods (data factories) are skipped.
- **EY-APEX-008**: `@isTest(SeeAllData=true)` on a class or method.
- **EY-APEX-009**: assignment to `.innerHTML` or `.outerHTML`, `.insertAdjacentHTML(…)` or `document.write(…)` in LWC JavaScript. Jest tests under `__tests__/` are skipped.
- **EY-APEX-010**: `eval(…)` or `new Function(…)` in LWC JavaScript.

## Salesforce Code Analyzer (when installed)
`--engine auto` (the default) checks that `sf` is on PATH and that `sf code-analyzer --help` succeeds, then runs:

```bash
sf code-analyzer run --workspace <path> --output-file <temp>/results.json
```

The v5 JSON `violations[]` are normalised into the envelope:

| Code Analyzer field | Envelope field |
|---|---|
| `engine` + `rule` | `rule` (for example `pmd:ApexSOQLInjection`) |
| `severity` 1/2/3/4/5 | `critical` / `high` / `medium` / `low` / `info` |
| `locations[primaryLocationIndex].file` | `file`, relative to `--path` (POSIX) |
| `startLine` / `endLine` | `line` / `end_line` |
| `message` | `message` |
| `resources[0]` | `recommendation` ("See <url>") |

Violations in ignored folders, or outside `--include`/`--exclude`, are dropped. Use `--engine builtin` to get the EY rule IDs even when Code Analyzer is installed, and `--engine code-analyzer` to require it (exit 3 if it is missing). Install it with `sf plugins install code-analyzer`.

## Triage guide
| Finding | Usual fix |
|---|---|
| SOQL/DML in loop | Bulkify: collect IDs, query once into a `Map<Id, SObject>`, update a `List` once after the loop |
| Hardcoded ID | Query by `DeveloperName`/external ID, or store it in Custom Metadata |
| Missing sharing | `with sharing` by default; `inherited sharing` for utilities; document any `without sharing` |
| SOQL injection | `Database.queryWithBinds(query, binds, AccessLevel.USER_MODE)` or bind variables |
| CRUD/FLS | `WITH USER_MODE`, `AccessLevel.USER_MODE` or `Security.stripInaccessible` |
| No assertions / SeeAllData | Create data in `@TestSetup`, assert outcomes with `Assert.areEqual` |
| LWC innerHTML / eval | Use template binding, `lightning-formatted-rich-text`, or `lwc:dom="manual"` only with sanitised content |
