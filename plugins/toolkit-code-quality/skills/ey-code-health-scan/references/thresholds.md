# Code health thresholds and metrics

The defaults below match `DEFAULTS` in `scripts/code_health.py`. A test checks that this table and the script agree.

## Thresholds

| Key | Default | Meaning |
|---|---|---|
| cc_warn | 10 | A function with cyclomatic complexity above this is reported as `medium` |
| cc_high | 20 | A function with cyclomatic complexity above this is reported as `high` |
| function_lines | 60 | A function longer than this many lines is reported as `low` |
| file_lines | 500 | A file longer than this many lines is reported as `low` |
| min_dup_lines | 6 | Size of the duplicate-detection window, in normalised code lines |

Override them per project in `.ey-agents/profile.yaml`:

```yaml
code_health:
  cc_warn: 12
  cc_high: 25
  function_lines: 80
  file_lines: 800
  min_dup_lines: 8
```

The `--min-dup-lines` flag wins over the profile. Every value must be a positive integer, and `min_dup_lines` must be at least 2; anything else exits with code 2.

## Rules

| Rule | Finding | Severity | Confidence |
|---|---|---|---|
| EY-CH-001 | Function cyclomatic complexity above `cc_warn` | medium, or high above `cc_high` | high |
| EY-CH-002 | Function longer than `function_lines` | low | high |
| EY-CH-003 | File longer than `file_lines` | low | high |
| EY-CH-004 | Duplicated block of at least `min_dup_lines` code lines (one finding per clone group) | low | medium |

## How each metric is measured

**Languages.** Python (`.py`), Java (`.java`), JavaScript (`.js .jsx .mjs .cjs`), TypeScript (`.ts .tsx`), C# (`.cs`), Go (`.go`) and Apex (`.cls .trigger`). Files over 1 MB are skipped, as are the standard ignored folders and generated or minified files.

**Cyclomatic complexity (CC).**
- Python uses the `ast` module: 1 + each `if`/`elif`, `for`, `while`, `except`, `assert`, conditional expression, `match` case, comprehension `for` and `if`, and each extra operand of `and`/`or`. Nested functions and classes are measured on their own.
- Other languages: comments and string literals are blanked first. A `{` opens a function when its header looks like a declaration (`name(...) {`, `func ...`, `=> {`, `-> {`, Apex `trigger Name on Object (...) {`) and not a control block (`if`, `for`, `switch`, `catch`, `new X() {`, ...). CC is 1 + the count of `if`, `for`, `foreach`, `while`, `case`, `catch`, `&&`, `||` and ternary `?` in the body (`?.`, `??` and `?:` type annotations do not count). Nested functions and lambdas are measured on their own.
- When the optional `lizard` package is importable, it replaces the built-in counter for Java, JS/TS, C# and Go (`summary.engine` says which one ran). Apex always uses the built-in counter.

**Function length.** Lines from the declaration (the function name) to the closing brace or last statement.

**File length.** Physical lines in the file.

**Duplication.** Each line is normalised: comments removed, string literals replaced by `S`, number literals by `0`, all whitespace removed. Lines with no letters or digits (a lone `}` or `);`) are dropped. A Rabin-Karp rolling hash runs over windows of `min_dup_lines` normalised lines across all files. Windows that match (after an exact text check, so hash collisions do not count) are merged into maximal clone groups. Overlapping repeats inside one file are ignored.
`summary.duplication_pct` = duplicated normalised lines / all normalised code lines × 100.

**Churn and hotspots.** When `--path` is inside a git repository, churn is the number of commits that touched the file (`git log --format= --name-only --relative`), with a minimum of 1. Without git, or in a repository with no commits, churn is 1 and `summary.churn_source` is `none`.
Hotspot score = CC × function length × churn. `--top N` (default 10) sets how many go into `summary.hotspots`; `artifacts.functions` has every function ranked by score.

## Known limits
- The built-in brace counter does not understand regex literals that contain braces or quotes, or C# verbatim strings with backslashes. Install `lizard` for those codebases.
- Without `lizard`, anonymous functions are named `(anonymous)`.
- Churn counts the whole history. On very large repositories the git call may take a while (it times out after 120 s).

## Reading the numbers
- CC 1–10: simple. 11–20: needs care and tests. Above 20: hard to test; split it.
- A hotspot with high CC and high churn is the best refactoring target: it is complex *and* it keeps changing.
- Duplication below 3% is typical of a healthy codebase. Above 10% usually means copy-paste that should be extracted.
