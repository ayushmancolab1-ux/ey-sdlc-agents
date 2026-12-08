# Story ID conventions for traceability

`scripts/trace_matrix.py` links a story ID to commits and tests only when the ID appears in the places below. The ID is matched with `--id-pattern` (default: `integrations.issue_key_pattern` from `.ey-agents/profile.yaml`, else `[A-Z]+-\d+`) as a whole word, so `STORY-1` does not match inside `STORY-12`. IDs are compared exactly: `STORY-001` and `STORY-1` are different stories.

## Where stories come from
| Source | Recognised |
|---|---|
| Requirement markdown (`--stories`, default `docs/sdlc/requirements`, all `*.md` recursively) | A heading containing an ID (`### STORY-1: Credit guard`) or a line starting with an ID, optionally after a bullet or bold (`- STORY-2: Export`, `- **STORY-3:** Audit`). The rest of the line is the title. |
| Jira CSV export (`--stories-csv`) | The `Issue key` column (or `Key`) and the `Summary` column, matched case-insensitively. Rows with an empty key are skipped. |

Not stories: IDs inside table rows (such as the epic table), in field lines (`- **Epic:** EPIC-01`) or in the middle of a sentence. The first definition of an ID wins; markdown comes before the CSV.

## Commits
`git log` (all history, or `--since TAG..HEAD`) is searched for IDs in the subject and body. The files changed by each linking commit are listed against the story. Write commit messages like:
```
feat(orders): add the credit-limit guard

Implements STORY-1
```

## Tests
A file is a test file when its path has a `test`, `tests` or `__tests__` folder, or its name matches `*Test.java`, `*Tests.java`, `*Test.cls`, `*Test.kt`, `*Test.cs`, `test_*.py`, `*_test.py`, `*.test.ts`/`.tsx`/`.js`/`.jsx` or `*.spec.ts`/`.tsx`/`.js`/`.jsx`.

Inside a test file, only IDs in **annotations** or **comments** count, not IDs in string literals or code:

| Stack | Example |
|---|---|
| JUnit 5 | `@Tag("STORY-1")` |
| Apex | `// STORY-21` above the test method |
| Jest / Vitest / Playwright | `// STORY-7` above the `it(...)` or `test(...)` |
| pytest | `# STORY-3` or `@pytest.mark.story("STORY-3")` |
| Block comments | `/* STORY-4 */` or ` * STORY-4` in a Javadoc |

## Rules
| Rule | Severity | Meaning | Typical fix |
|---|---|---|---|
| EY-RTM-001 | medium | Story has no linked tests | Tag the tests that cover it, or write them (ey-test-case-generation) |
| EY-RTM-002 | low | A test references an ID that is not a known story | Fix the typo, or add the story to the requirements |
| EY-RTM-003 | low | Story has no commits mentioning it (git repositories only) | Mention the ID in the implementing commit messages; check the `--since` range |

## Outputs
| Flag | Writes |
|---|---|
| (none) | The report to stdout: Markdown with a summary, the findings and the full matrix; or the JSON envelope with `--format json` |
| `--output FILE` | The same report to FILE |
| `--csv FILE` | The matrix as CSV: `story_id,title,source,status,tests,commits,files` (lists joined with `;`) |
| `--save` | `traceability.csv` and `traceability.md` (overwritten each run) plus a timestamped report, all under `<paths.reports>/ey-traceability-matrix/` (default `.ey-agents/reports/`) |

`--stories` and `--stories-csv` are relative to `--path`; `--output` and `--csv` are relative to the current directory (pass absolute paths when running from the skill folder).
