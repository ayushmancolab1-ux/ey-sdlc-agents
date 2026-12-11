# Edge-case catalogue

Pick the rows that apply to each field. Label every edge-case record with what it tests (for example a `scenario` column or a fixture name) so failures are easy to read.

## Strings
- Empty string, single character, exactly the maximum length, maximum + 1.
- Leading and trailing spaces; only whitespace; tabs and newlines.
- Unicode: accented Latin (`José`, `Zoë`), CJK (`山田`), right-to-left (`مرحبا`), combining characters, emoji (`👩🏽‍💻`, multi-code-point).
- Names: single name (mononym), hyphenated and apostrophes (`O'Brien`), very long, `Null` and `Test` as real surnames.
- Injection-shaped text for negative tests: `' OR '1'='1`, `<script>`, `../`, `${7*7}`. These test escaping; they must never be executed.

## Numbers and money
- 0, 1, -1, the type's minimum and maximum, max + 1 for negative tests.
- Decimal precision at the column's scale and one digit beyond; rounding half-up versus half-even cases (`0.005`).
- Currency with zero decimals (JPY) and three decimals (BHD).
- Very large totals that overflow 32-bit integers.

## Dates and times
- Leap day (`2024-02-29`), end of month, end of year, 1 January.
- Daylight-saving transitions in the target time zone (the missing and repeated hour).
- UTC versus local midnight; dates before 1970 and after 2038.
- Start date equal to end date; end before start (negative test).

## Identifiers and keys
- Duplicate natural keys for uniqueness tests (negative).
- Orphan foreign keys (negative), and parents with zero, one and many children.
- Case-only differences (`ABC` vs `abc`) where comparison rules matter.

## Collections and volume
- Empty list, one item, the page size, page size + 1, the configured maximum.
- Salesforce: 200 records to cross a trigger batch boundary.

## Status and lifecycle
- Every enum value at least once, including rarely used ones.
- Every allowed transition, and one disallowed transition (negative).
- Soft-deleted, archived and expired records.

## Contact and address
- Addresses without postcodes, multi-line addresses, PO boxes.
- International phone formats with and without the `+` prefix (from reserved ranges only).
- Email with plus-addressing and subdomains, all on reserved domains.

## Null and missing
- Null in every nullable column; missing optional fields in JSON; explicit `null` versus absent key.
