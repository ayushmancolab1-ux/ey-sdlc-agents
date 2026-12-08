# Coverage report formats

`scripts/coverage_gaps.py` detects the format from the file content, not the file name. Pass each report with `--report`; several reports (even of different formats) are merged, adding hit counts for the same file and line.

| Format | Detected by | Typical producer and path | Line detail | Classes | Functions |
|---|---|---|---|---|---|
| `cobertura` | XML root `<coverage>` | coverage.py `coverage xml`, pytest-cov, .NET coverlet, Jest `cobertura` reporter: `coverage.xml` | yes (`<line number hits>`) | `<class>` | `<method>` |
| `jacoco` | XML root `<report>` | JaCoCo Maven/Gradle: `target/site/jacoco/jacoco.xml`, `build/reports/jacoco/test/jacocoTestReport.xml` | yes (`<line nr ci>`: covered when `ci > 0`) | `<class>` LINE counter | `<method>` LINE counter |
| `lcov` | a line starting `SF:` | Jest/Vitest/c8/nyc `lcov` reporter: `coverage/lcov.info` | yes (`DA:line,hits`) | no | `FN`/`FNDA` (called or not) |
| `istanbul-final` | JSON object whose values all have `statementMap` | Jest/Vitest/nyc `json` reporter: `coverage/coverage-final.json` | yes (statement start lines) | no | `fnMap`/`f` (called or not) |
| `istanbul-summary` | JSON with `total.lines` | `json-summary` reporter: `coverage/coverage-summary.json` | no (file totals only) | no | no |
| `apex` | JSON with `result.coverage.coverage[]` | `sf apex run test --code-coverage --json > apex.json` | yes (`lines: {"12": 0 or 1}`) | the class is the file | no |

Anything else exits with code `2` and the message `unknown coverage format`. XML with inline DTD or entity declarations is refused (XXE protection); an external DOCTYPE such as JaCoCo's `report.dtd` is ignored.

### Shapes, minimal examples
```text
LCOV                    SF:src/utils/format.ts / FN:7,formatDate / FNDA:0,formatDate / DA:7,0 / end_of_record
Istanbul summary        {"total": {"lines": {...}}, "/abs/src/App.tsx": {"lines": {"total": 20, "covered": 11}}}
Apex (sf CLI JSON)      {"result": {"coverage": {"coverage": [{"name": "AccountService", "totalLines": 5,
                          "lines": {"3": 1, "8": 0}}]}}}
```

## How file paths are resolved
Reports use different path styles. Each path becomes POSIX and relative to `--path`:
1. Backslashes become `/`, and a prefix equal to the `--path` directory is removed (case-insensitive, for Windows drive letters).
2. Cobertura: each `<source>` + `filename` is tried; the first that exists under `--path` wins.
3. JaCoCo paths are `package/SourceFile.java`; if that doesn't exist, the unique repository file ending in that suffix is used (for example `src/main/java/com/example/orders/OrderService.java`).
4. Apex entries are class or trigger names; the unique `<Name>.cls` or `<Name>.trigger` in the repository is used, else `<Name>.cls`.
5. Absolute paths from another machine (CI) stay as they are. Run the script where the report's paths make sense, or compare by suffix when reading the output.

## Measures
- **Line coverage** per file = lines with hits > 0 / coverable lines in the report. Istanbul summary files use the report's own totals.
- **EY-COV-001** fires when a file is below the threshold: `high` when below half the threshold, else `medium`. The message lists the first uncovered ranges; all ranges are in `artifacts.files[].uncovered_ranges` (for example `["5-6", "8"]`).
- **EY-COV-002** (low) fires per class below the threshold, only in files with more than one class (one class per file would repeat EY-COV-001).
- **EY-COV-003** (low) fires per function below the threshold. LCOV and Istanbul only know whether a function was called, so this means "never called by tests".
- **Threshold:** `--threshold`, else `testing.coverage_threshold` in `.ey-agents/profile.yaml`, else 80.

## Diff coverage (`--diff-base REF`)
1. Runs `git diff -U0 --no-color REF --` in `--path` (the working tree compared with `REF`, so uncommitted edits count).
2. Takes the added side of each hunk header `@@ -a,b +c,d @@`: lines `c` to `c+d-1` (deleted-only hunks add nothing).
3. Matches each changed file to a report file by exact path or path suffix. Changed lines that the report counts as coverable are either covered or not; other changed lines (comments, blank lines, declarations) are ignored.
4. Reports `summary.diff.pct`, one **EY-COV-005** (medium) per file with uncovered changed lines (with ranges) and **EY-COV-004** (high) when the overall diff coverage is below the threshold.
5. Changed files that are missing from the report are listed in `artifacts.diff.not_in_report`. A changed source file there usually means a stale report, or a file that no test loads at all.

The JSON `summary.diff` is `null` without `--diff-base`, and `pct` is `null` when no changed line is coverable.

## Reading the result
| Situation | What to suggest |
|---|---|
| EY-COV-005 on business logic | Write a focused test for the listed lines before merging |
| EY-COV-001 high on a large file | Start with its public entry points; split the file if it is hard to test |
| EY-COV-003 on a handler or error path | Add a negative-path test (invalid input, exception) |
| A file in `not_in_report` | Regenerate coverage; if still absent, nothing imports it in tests |
| Generated code, DTOs, config | Propose excluding it in the coverage tool config (with user approval) |
