---
name: ey-release-notes
description: >-
  Generates release notes and changelog sections from git history between two tags or refs, grouping
  Conventional Commits into features, fixes, performance, breaking changes and others, linking issue keys,
  and listing contributors. Use when the user asks for release notes, a changelog, what changed since the
  last release, or a version summary. Not for the release go/no-go assessment (use ey-release-readiness).
license: Proprietary. See LICENSE in the source repository.
compatibility: "Requires Python 3.10+ (standard library only) and git. No network access."
metadata:
  version: "1.0.0"
  catalog: "toolkit"
  kit: "delivery-governance"
  owner: "ey-sdlc-agents"
---

# Release Notes Generator
Turns the Conventional Commits between two refs into a grouped, CHANGELOG-ready release-notes section.

## When to use
- "Write the release notes for 1.4.0", "what changed since the last release?", "update the CHANGELOG".
- Preparing a tag, a release PR, a sprint demo summary or a version announcement.
- When **ey-release-readiness** needs the change list for the release range.

## When not to use
- Deciding whether a release can go live: use **ey-release-readiness**.
- Mapping stories to commits and tests for audit evidence: use **ey-traceability-matrix**.
- Reviewing the code in the range: use **ey-code-review**.

## Before you start
<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

## Workflow
1. Run the script with `--help` first (see *Scripts*). Don't read the script source unless it fails.
2. Work out the range. By default it runs from the latest tag before `--to` up to `HEAD`. If the user names versions, pass `--from <old tag> --to <new tag or HEAD>`. Use `--version-label` for the heading (for example `1.4.0`).
3. If the profile or the user gives an issue tracker URL, pass `--issue-url-template "https://<tracker>/browse/{key}"` so keys become links.
4. Run with `--format json` and read `summary`: `commits`, `non_conventional`, `breaking`, `by_section`. The ready-made section is in `artifacts.markdown`.
5. Edit for readers, without inventing changes:
   - Lead with **Breaking changes** and say what users must do (the `BREAKING CHANGE:` footer text is included).
   - Rewrite entries under **Other changes** (non-conventional commits, one `EY-RN-001` info finding each) into the right section only when the commit clearly says what it is; otherwise leave them.
   - Drop pure noise (for example "fix typo" chores) only if the user agrees.
6. To update the changelog, insert the section at the top of `CHANGELOG.md` (below its title) and show the user the diff. Don't commit or tag.

## Scripts
Run `python3 scripts/release_notes.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

```bash
python3 scripts/release_notes.py --path <repo>                                  # latest tag..HEAD, markdown
python3 scripts/release_notes.py --path <repo> --from v1.2.0 --to v1.3.0 --format json
python3 scripts/release_notes.py --path <repo> --version-label 1.4.0 --issue-url-template "https://jira.example.com/browse/{key}"
```
- Flags: `--from TAG` (exclusive; default the latest tag reachable from the parent of `--to`, or all history when there are no tags), `--to REF` (default `HEAD`), `--issue-pattern REGEX` (default `integrations.issue_key_pattern` from the profile, else `[A-Z]+-\d+`), `--issue-url-template URL` (must contain `{key}`), `--version-label LABEL` (default `--to`, or `Unreleased` for `HEAD`).
- Exit codes: `0` ok, `2` usage error (unknown ref, not a git repository, bad regex or template), `3` git is missing. Findings are info only, so `--fail-on` never returns `1`.
- JSON: `summary.from`, `to`, `version`, `date` (commit date of `--to`), `commits`, `conventional`, `non_conventional`, `breaking`, `contributors`, `issues`, `by_section`; `artifacts.sections` (entries with `sha`, `type`, `scope`, `subject`, `breaking`, `notes`, `issues`, `author`), `artifacts.contributors`, `artifacts.issues` and `artifacts.markdown`.
- Merge commits are skipped. See [the parsing rules](references/conventional-commits.md).

## Output
- Markdown (the default format) is the section itself: `## <version> (<date>)`, then `### Breaking changes`, `Features`, `Fixes`, `Performance`, the other types, `Other changes` and `Contributors`.
- Optional saved reports: `.ey-agents/reports/ey-release-notes/<YYYYMMDD-HHMM>.{md,json}` with `--save`.

## Guardrails
- Never invent, merge away or reword a change so that it says something the commits don't. Each bullet keeps its short SHA.
- Contributors are names only. Never add email addresses.
- Don't commit, tag or push. Show the CHANGELOG change and let the user commit it.
- The script is read-only and makes no network calls; issue keys are linked, not looked up.

## Works with
- **ey-release-readiness** uses these notes as the change list in the go/no-go pack.
- **ey-traceability-matrix** links the same issue keys to tests for audit evidence.
- **ey-sdlc-orchestrator** attaches the notes to the Release gate.
