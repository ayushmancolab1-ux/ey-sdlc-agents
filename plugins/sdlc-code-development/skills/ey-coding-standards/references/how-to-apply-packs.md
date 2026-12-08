# How to apply the standards packs

This page explains how `ey-coding-standards` chooses packs, resolves conflicts, maps linter output to rule IDs and decides which fixes are safe. The packs themselves sit next to this file in `packs/` (start with [ey-general](packs/ey-general.md)). They are vendored from `shared/standards-packs/` in the source repository, so change them there, never here.

## 1. Selecting packs

Use `standards.packs` from `.ey-agents/profile.yaml` when it exists. Otherwise select packs from what the repository contains, and say what you selected:

| Signal in the repository | Pack |
|---|---|
| Always | `ey-general`, `security-owasp` |
| `pom.xml`, `build.gradle(.kts)`, `*.java` | `java-spring` (Spring rules apply only if Spring Boot is a dependency) |
| `*.csproj`, `*.sln`, `global.json` | `dotnet` |
| `package.json`, `tsconfig.json`, `*.ts`, `*.tsx`, `*.js` | `javascript-typescript` |
| `pyproject.toml`, `requirements*.txt`, `setup.cfg`, `*.py` | `python` |
| `sfdx-project.json`, `*.cls`, `*.trigger`, `force-app/**/lwc/` | `salesforce-apex-lwc` |

A Salesforce project usually needs both `salesforce-apex-lwc` and `javascript-typescript` (for LWC JavaScript). In that case `EY-SF-` rules win for files under `lwc/`.

### Which rules apply to which files

| Pack | Applies to |
|---|---|
| `ey-general`, `security-owasp` | All source, test and config files in scope |
| `java-spring` | `*.java`, `application*.properties`, `application*.yml` |
| `dotnet` | `*.cs`, `*.csproj`, `Directory.Build.props`, `.editorconfig` |
| `javascript-typescript` | `*.ts`, `*.tsx`, `*.js`, `*.jsx`, `*.mjs`, `*.cjs`, `tsconfig*.json`, `eslint.config.*` |
| `python` | `*.py`, `pyproject.toml` |
| `salesforce-apex-lwc` | `*.cls`, `*.trigger`, `lwc/**/*.{js,html}` |

**Always skip:** `node_modules/`, `dist/`, `build/`, `target/`, `bin/`, `obj/`, `out/`, `.venv/`, `venv/`, `__pycache__/`, `.sfdx/`, `.sf/`, `coverage/`, lockfiles, minified files (`*.min.js`), generated clients (`**/generated/**`, OpenAPI codegen output) and vendored third-party code. Treat database migrations as read-only history: report only security rules on them.

## 2. Precedence

From strongest to weakest:

1. Project rules in `.ey-agents/standards/*.md` (the file named in `standards.overrides` first).
2. Language packs (`java-spring`, `dotnet`, `javascript-typescript`, `python`, `salesforce-apex-lwc`).
3. `security-owasp`.
4. `ey-general`.
5. The repository's existing conventions, where none of the above speaks.

When a language rule and a general rule describe the same thing (for example `EY-JAVA-012` and `EY-GEN-018`), cite the more specific one only. Don't double-count.

### Project override format

Project rules files use this shape. Read them literally: an override applies only to the rule ID it names.

```markdown
## Overrides
- EY-JS-010: off. Next.js route files need default exports.
- EY-GEN-006: severity info. Legacy batch module, tracked in PAY-120.
- EY-JAVA-025: off for module `legacy-reports` only.

## Additional rules
### PRJ-001: Prefix feature flags with the team code
- **Severity:** warn · **Category:** naming
- **Rationale:** Flags are shared across teams in one flag service.
```

`PRJ-` rules are cited and reported exactly like pack rules. If an override names a rule ID that doesn't exist, mention it in the report's notes and ignore it.

### Inline suppressions

Honour the stack's own suppression comments when they give a reason:

| Stack | Accepted form |
|---|---|
| Any | `ey-standards-ignore EY-XXX-NNN: <reason>` on the line or the line above |
| Java | `@SuppressWarnings("...")` with a comment, `// CHECKSTYLE:OFF` blocks with a reason, `@SuppressWarnings("PMD.RuleName")` |
| .NET | `#pragma warning disable CAxxxx // reason`, `[SuppressMessage(..., Justification = "...")]` |
| JS/TS | `// eslint-disable-next-line rule -- reason` |
| Python | `# noqa: CODE  reason` |
| Apex | `@SuppressWarnings('PMD.RuleName')` with a comment |

A suppression with no reason is itself an `info` finding against the suppressed rule.

## 3. Running the project's tools

Run the configured tools in check mode first, and only use the fix form in fix mode after the user confirms.

| Stack | Check | Fix |
|---|---|---|
| Java (Maven) | `mvn -q spotless:check checkstyle:check` | `mvn -q spotless:apply` |
| Java (Gradle) | `./gradlew spotlessCheck checkstyleMain` | `./gradlew spotlessApply` |
| .NET | `dotnet format --verify-no-changes` | `dotnet format` |
| JS/TS | `npx prettier --check <paths>` and `npx eslint <paths>` | `npx prettier --write <paths>` |
| Python | `ruff format --check <paths>` and `ruff check <paths>` | `ruff format <paths>` and `ruff check --fix <paths>` |
| Salesforce | `npx prettier --check "force-app/**/*.{cls,trigger,js,html}"`, `sf code-analyzer run` | `npx prettier --write <paths>` |

Notes:
- Use the project's scripts (`npm run lint`, `make lint`) when they exist, because they carry the right config.
- `ruff check --fix` applies only fixes ruff marks safe. Never add `--unsafe-fixes`.
- `eslint --fix` applies every fixable rule in the config, some of which aren't on the safe list. Prefer fixing safe rules one by one, or review the diff and revert the rest.
- If a tool isn't installed, don't install it. Review by reading and note in the report that installing it would make the check deterministic.

## 4. Mapping linter output to rule IDs

Report a linter finding under the pack rule it enforces. If there's no mapping, report it as *advisory* with the linter's own rule name.

| Linter rule | Pack rule |
|---|---|
| ESLint `@typescript-eslint/no-explicit-any` | EY-JS-005 |
| ESLint `@typescript-eslint/no-non-null-assertion` | EY-JS-006 |
| ESLint `prefer-const`, `no-var` | EY-JS-007 |
| ESLint `eqeqeq` | EY-JS-008 |
| ESLint `@typescript-eslint/consistent-type-imports` | EY-JS-009 |
| ESLint `@typescript-eslint/no-floating-promises`, `no-misused-promises` | EY-JS-011 |
| ESLint `@typescript-eslint/only-throw-error` | EY-JS-012 |
| ESLint `@typescript-eslint/prefer-nullish-coalescing` | EY-JS-013 |
| ESLint `@typescript-eslint/switch-exhaustiveness-check` | EY-JS-015 |
| ESLint `no-console` | EY-JS-018 |
| ESLint `@typescript-eslint/ban-ts-comment` | EY-JS-019 |
| ESLint `no-eval`, `no-implied-eval`, `react/no-danger` | EY-JS-020 |
| ESLint `react-hooks/rules-of-hooks`, `react-hooks/exhaustive-deps` | EY-JS-021 |
| ESLint `vitest/no-focused-tests`, `jest/no-focused-tests` | EY-JS-024 |
| ESLint `no-unused-vars`, `@typescript-eslint/no-unused-vars` | EY-GEN-009 |
| ruff `F401`, `F841` | EY-GEN-009 |
| ruff `N8xx` | EY-PY-002 |
| ruff `ERA001` | EY-GEN-012 |
| ruff `FIX002`, `TD003` | EY-GEN-013 |
| ruff codes listed in brackets in the `python` pack | That rule |
| .NET `CS8600`–`CS8604`, `CS8618` | EY-NET-003 |
| .NET `IDE0161` | EY-NET-004 |
| .NET `CA2200` | EY-NET-009 |
| .NET `CA2254`, `CA1848` | EY-NET-012, EY-NET-013 |
| .NET `CA1852` | EY-NET-022 |
| .NET `CA2007` (libraries only) | EY-NET-021 |
| .NET `CS1591` | EY-NET-025 |
| .NET `IDE0005` | EY-GEN-009 |
| Checkstyle `TypeName`, `MethodName`, `ConstantName`, `PackageName`, `MemberName` | EY-JAVA-002 |
| Checkstyle `UnusedImports`, PMD `UnusedPrivateField`, `UnusedLocalVariable` | EY-GEN-009 |
| PMD `EmptyCatchBlock` (Java and Apex) | EY-GEN-014 (Java), EY-SF-012 (Apex) |
| PMD `AvoidCatchingGenericException` | EY-GEN-015 |
| PMD `PreserveStackTrace` | EY-GEN-016 |
| PMD `SystemPrintln` | EY-GEN-018 |
| PMD `CloseResource` | EY-JAVA-010 |
| PMD Apex `ApexSharingViolations` | EY-SF-001 |
| PMD Apex `ApexCRUDViolation` | EY-SF-002 |
| PMD Apex `ApexSOQLInjection` | EY-SF-004 |
| PMD Apex `ApexSuggestUsingNamedCred` | EY-SF-005 |
| PMD Apex `OperationWithLimitsInLoop` | EY-SF-006 |
| PMD Apex `AvoidLogicInTrigger` | EY-SF-009 |
| PMD Apex `AvoidHardcodingId` | EY-SF-010 |
| PMD Apex `ClassNamingConventions`, `MethodNamingConventions` | EY-SF-011 |
| PMD Apex `AvoidDebugStatements` | EY-SF-014 |
| PMD Apex `ApexDoc` | EY-SF-015 |
| PMD Apex `ApexUnitTestShouldNotUseSeeAllDataTrue` | EY-SF-016 |
| PMD Apex `ApexUnitTestClassShouldHaveAsserts` | EY-SF-017 |
| ESLint LWC `@lwc/lwc/no-api-reassignments` | EY-SF-020 |
| ESLint LWC `@lwc/lwc/no-document-query` | EY-SF-021 |
| ESLint LWC `@lwc/lwc/no-inner-html` | EY-SF-022 |
| Any formatter "would reformat" result | The stack's formatting rule (EY-GEN-001, EY-JS-002, EY-PY-001, EY-NET-005) |

## 5. Safe and manual fixes

A fix is **safe** only if it cannot change runtime behaviour, public API or test outcomes, and a reviewer can verify it from the diff alone. The pack's **Fix** column marks these. In practice:

| Safe (fix mode may apply after confirmation) | Manual (list for a human) |
|---|---|
| Formatting by the project's formatter | Renaming public or cross-file symbols |
| Removing unused imports and unused private locals | Changing exception types, catch blocks or error flow |
| Deleting commented-out code | Splitting functions or classes, reducing nesting |
| `var` to `let`/`const`, `import type`, file-scoped namespaces | Changing logging content, levels or what is logged |
| `throw ex;` to `throw;` (C#) | Adding validation, null handling, timeouts or transactions |
| `javax.*` to `jakarta.*` imports when the dependency is already Jakarta | Any security rule (`EY-SEC-`, `EY-SF-001`–`005`) |
| SLF4J/.NET log concatenation to placeholders with the same text | Anything touching tests' assertions or fixtures |
| `typing.List` to `list`, `Optional[X]` to `X \| None` (Python 3.10+) | Adding docs where the contract is unclear |

Even for safe fixes:
- Apply them only to files in scope, and keep each rule's fixes easy to review (one commit-sized group per rule when the user wants commits).
- If a safe fix fails to compile or breaks a test, revert it and move it to the manual list with the reason.
- Never mix safe fixes with manual changes in one edit.

## 6. Severity, verdict and the code gate

| Pack severity | Meaning | In an `ey-code-review` report |
|---|---|---|
| `error` | Must be fixed before merge | Major (Blocker if it is an exploitable `EY-SEC-` or `EY-SF-` security issue) |
| `warn` | Should be fixed; may be accepted with a follow-up | Minor |
| `info` | Recommendation | Info |

**Verdict:** *Compliant* when there is no `error` or `warn`. *Compliant with warnings* when there are `warn` items only. *Non-compliant* when any `error` remains. A project override that changes a severity also changes the verdict.

## 7. Writing findings well

- One finding per rule per file: give a count and up to five `file:line` locations, then "and N more".
- Quote the offending code in one line at most, and show the fix in the rule's Good style.
- Explain project-specific context briefly ("this module is called from the batch job, so EY-JAVA-020 timeouts matter here").
- Mark findings you inferred without tool evidence as *reviewed by reading*, so the reader knows which checks were deterministic.
- Credit good practice in the summary when a pack area is fully compliant. It tells the team what to keep doing.
