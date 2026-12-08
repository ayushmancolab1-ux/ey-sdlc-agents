# Scaffold checklist

Use it twice: once to build the plan tree (what is missing), and once at the end to report what is done. Mark each item done, already present, declined by the user, or n/a.

## 1. Safety first
- [ ] Working tree clean, or the user accepted mixing changes.
- [ ] Plan tree shown and confirmed before any write.
- [ ] Every existing file that changes was shown as a diff and approved individually.
- [ ] New dev dependencies listed and approved.

## 2. Structure
- [ ] Source, test and resource folders follow the stack convention (see the stack README).
- [ ] One module or package per bounded area; no "utils" dumping ground at the root.
- [ ] `.gitignore` covers build output, dependencies, IDE files, local env files and `.ey-agents/reports/`.
- [ ] Generated code and build output are not committed.

## 3. Editor and formatting
- [ ] `.editorconfig` at the repo root with `root = true`.
- [ ] One formatter per language, configured in the repo (not only in IDE settings).
- [ ] A format **check** command exists for CI, separate from the format **fix** command.

## 4. Linting and static analysis
- [ ] Linter config committed, with the recommended rule set as the base.
- [ ] Lint runs on the command line with a non-zero exit on errors.
- [ ] Formatter and linter don't fight (for example, `eslint-config-prettier` disables stylistic ESLint rules).
- [ ] Security-relevant rules are on (for example, ruff `S`, Apex security rules, .NET analyzers).

## 5. Hooks
- [ ] Pre-commit hook runs format and lint on staged files only (fast), not the full test suite.
- [ ] Hook setup is reproducible for every developer (installed by `npm install` / `pre-commit install` / documented).
- [ ] Hooks can be bypassed in an emergency, and CI repeats the same checks so nothing relies on hooks alone.

## 6. Tests
- [ ] Test runner configured with one command to run all tests.
- [ ] Coverage reported in a machine-readable format (JaCoCo XML, Cobertura, LCOV) for CI and the coverage toolkit.
- [ ] Coverage threshold from `testing.coverage_threshold` (default 80) wired in, or noted as a follow-up.
- [ ] Test results written as JUnit XML where the runner supports it, so CI can display them.

## 7. CI pipeline
- [ ] Triggers on pull requests and on the default branch.
- [ ] Steps in order: checkout → set up toolchain (with cache) → install (locked) → format check → lint → test with coverage → build.
- [ ] Uses the lockfile (`npm ci`, `--locked`, `-B` for Maven) so builds are reproducible.
- [ ] Least-privilege permissions (`permissions: contents: read` on GitHub Actions).
- [ ] No secrets in the file; any needed secret referenced from the CI secret store by name.
- [ ] Test results and coverage published as artefacts.

## 8. README sections (add only what is missing)
- [ ] One-paragraph purpose.
- [ ] Prerequisites (language and tool versions).
- [ ] Build, run, test, lint and format commands.
- [ ] Configuration: environment variables with safe example values, and where secrets come from.
- [ ] Project structure (short tree).
- [ ] How to contribute: branch naming, commit convention, hooks, CI checks.

## 9. EY SDLC profile
- [ ] `.ey-agents/profile.yaml` exists with `stack`, `standards.packs`, `testing`, `gates` and `paths`, or the user chose to run `npx github:<org>/ey-sdlc-agents init` later.
- [ ] `.ey-agents/reports/` is in `.gitignore`.

## 10. Verification
- [ ] Format check, lint and tests ran locally (or the reason they couldn't is stated).
- [ ] Existing violations listed, not silently fixed; **ey-coding-standards** suggested for the clean-up.
