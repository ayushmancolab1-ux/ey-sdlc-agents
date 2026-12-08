# Conventional Commits: how the script reads them

The script follows [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/). This page describes exactly what `scripts/release_notes.py` recognises.

## Header
```
<type>(<optional scope>)<optional !>: <subject>
```
- `type` is case-insensitive and must be one of the types in the table below. Any other type (for example `wip:`) counts as non-conventional.
- There must be a space after the colon. `feat:add` is non-conventional.
- `!` before the colon marks a breaking change.

## Footer
A line in the body that starts with `BREAKING CHANGE:` or `BREAKING-CHANGE:` marks a breaking change. Its text is appended to the entry after a dash, so readers see what to do. Footers on non-conventional commits are ignored.

## Sections (in output order)
| Section | Types |
|---|---|
| Breaking changes | any type with `!` or a `BREAKING CHANGE:` footer (listed only here, not in its type section) |
| Features | `feat` |
| Fixes | `fix` |
| Performance | `perf` |
| Documentation | `docs` |
| Refactoring | `refactor` |
| Chores | `chore` |
| CI | `ci` |
| Build | `build` |
| Tests | `test` |
| Style | `style` |
| Reverts | `revert` |
| Other changes | everything else; each one also gets an `EY-RN-001` info finding |
| Contributors | unique author names, sorted case-insensitively; never emails |

Empty sections are left out. Entries are oldest first. Merge commits are skipped (`git log --no-merges`).

## Entry format
```
- **<scope>:** <subject>[ — <breaking note>][ (<issue keys only found in the body>)] (<short sha>)
```
Issue keys are matched with `--issue-pattern` (default: `integrations.issue_key_pattern` from `.ey-agents/profile.yaml`, else `[A-Z]+-\d+`) in the subject and body. With `--issue-url-template`, every key becomes a Markdown link, with `{key}` replaced by the key.

## Range
- `--to` defaults to `HEAD`.
- `--from` defaults to `git describe --tags --abbrev=0 <to>^`: the latest tag reachable from the parent of `--to`. That way a freshly tagged `HEAD` (or `--to v1.4.0`) gets the notes for its own release rather than an empty range. With no tags at all, the whole history up to `--to` is used.
- The date in the heading is the committer date of `--to` (`YYYY-MM-DD`).

## Good commit messages
| Instead of | Write |
|---|---|
| `Update stuff` | `fix(cart): handle an empty cart on checkout` |
| `added export PROJ-12` | `feat(api): add CSV export (PROJ-12)` |
| `remove v1` | `feat!: remove the v1 API` plus a `BREAKING CHANGE: /v1 routes are gone; use /v2` footer |
