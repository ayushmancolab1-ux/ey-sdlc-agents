# Test impact mapping rules

`scripts/test_impact.py` decides which tests a change can affect with static rules only. It never runs code.

## 1. Changed files
`git diff --name-only --relative BASE...HEAD` run in `--path`. The three-dot form diffs `HEAD` against the merge-base of `BASE` and `HEAD`, so commits that landed on `BASE` after the branch was cut don't count. Uncommitted and untracked changes are not included. `--include` and `--exclude` filter the list.

A changed `X-meta.xml` (Salesforce metadata sidecar) is treated as a change to `X`.

## 2. Classification
| Kind | Matches | Effect |
|---|---|---|
| `build` | `pom.xml`, `build.gradle(.kts)`, `settings.gradle(.kts)`, `gradle.properties`, `package.json`, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `requirements*.txt`, `pyproject.toml`, `setup.py`, `setup.cfg`, `tox.ini`, `pytest.ini`, `conftest.py`, `jest/vitest/vite/babel.config.*`, `tsconfig*.json`, `.babelrc`, `sfdx-project.json`, `.forceignore` | **run all** (`EY-TIS-002`) |
| `test` | see *Test files* below | selected as is (reason `changed`), unless deleted |
| `source` | `.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.mjs`, `.cjs`, `.java`, `.cls`, `.trigger` | mapped by convention and imports; **run all** if nothing maps (`EY-TIS-001`) |
| `doc` | `.md`, `.rst`, `.adoc`, `.txt`, images, `LICENSE`, `NOTICE`, `CODEOWNERS`, `.gitignore`, `.editorconfig`, `.gitattributes` | ignored |
| `other` | anything else (YAML/properties config, SQL, HTML, CSS, Kotlin…) | **run all** (`EY-TIS-002`), because its impact cannot be mapped |

### Test files
- Python: `test_*.py`, `*_test.py`
- JavaScript/TypeScript: `*.test.*`, `*.spec.*` (js, jsx, ts, tsx, mjs, cjs), and any of those extensions under `__tests__/`
- Java: `*Test.java`, `*Tests.java`, `*IT.java`, `Test*.java`
- Apex: `*Test.cls`, `*_Test.cls`, `*Tests.cls`, and any `.cls` containing `@isTest` (case-insensitive)

## 3. Naming conventions (reason `convention`)
A test is selected when its file name (in any folder) is a conventional name for the changed file:

| Changed file | Test names |
|---|---|
| `foo.py` | `test_foo.py`, `foo_test.py` |
| `Foo.java` | `FooTest.java`, `FooTests.java`, `FooIT.java`, `TestFoo.java` |
| `x.ts` (any JS/TS extension) | `x.test.<ext>`, `x.spec.<ext>` for every JS/TS extension |
| `Foo.cls`, `Foo.trigger` | `FooTest.cls`, `Foo_Test.cls`, `FooTests.cls` |

Matching by file name across folders can over-select when two modules share a name. That is the safe direction.

## 4. Import graph (reason `import`)
The script builds "file A is used by file B" edges for the whole repository, then walks them breadth-first from each changed source file until it reaches test files. It does not walk past a test file. The shortest chain is kept in `chain`, which reads source first: `["app/calc.py", "app/service.py", "tests/test_service.py"]`. The Markdown shows it as `app/calc.py <- app/service.py <- tests/test_service.py`, where `a <- b` means "a is imported by b".

| Language | Edges come from |
|---|---|
| Python | `import a.b` and `from a.b import c` (parsed with `ast`); relative imports (`from . import x`, `from ..pkg import y`) are resolved from the file's folder. A module name matches any file whose dotted path ends with it, so `src/` layouts work. |
| JavaScript/TypeScript | relative specifiers only (`./`, `../`) in `import … from`, side-effect `import '…'`, dynamic `import('…')`, `export … from` and `require('…')`. Tries the path as is, with each JS/TS extension, and `/index.<ext>`; `./x.js` also matches `x.ts`. Package imports (`react`) are ignored. |
| Java | `import a.b.C;`, `import a.b.*;`, `import static a.b.C.m;` resolved by fully qualified class name, plus any class of the **same package** whose simple name appears as a word in the file (same-package use needs no import). |
| Apex | one global namespace: any `.cls` class name that appears as a word in a class or trigger (case-insensitive). |

## 5. Confidence and the "run all" fallback
`summary.confidence` is `high` when every changed source file maps to at least one test and no build or unmappable file changed. Otherwise it is `low`, `summary.run_all` is `true`, `summary.run_all_reasons` explains each cause, and `artifacts.commands` also holds a `scope: "all"` command for every runner whose language has tests in the repository. The selected commands are still printed, as a fast first pass.

Static analysis can't see: reflection and string-based loading, Spring or other DI wiring by configuration, dynamic import paths, Apex triggers fired by DML in tests, test data files, and end-to-end or contract tests that call a deployed service. Recommend the full suite before a release whatever the confidence.

## 6. Commands
| Runner | Selected | All |
|---|---|---|
| `pytest` | `pytest <paths>` | `pytest` |
| `jest` | `npx jest --runTestsByPath <paths>` | `npx jest` |
| `vitest` | `npx vitest run <paths>` | `npx vitest run` |
| `maven` | `mvn test -Dtest=A,B -Dsurefire.failIfNoSpecifiedTests=false` | `mvn test` |
| `gradle` | `./gradlew test --tests A --tests B` (`gradle` without a wrapper) | `./gradlew test` |
| `sf` | `sf apex run test --class-names A --class-names B --wait 30` | `sf apex run test --test-level RunLocalTests --wait 30` |

`--runner auto` picks pytest for Python; Vitest when `package.json` lists `vitest`, else Jest; Gradle when there is a `build.gradle(.kts)` and no `pom.xml`, else Maven; `sf` for Apex. With an explicit `--runner`, only tests in that runner's language get a command; the rest are listed in `artifacts.tests_without_runner`. Paths are POSIX and quoted for a POSIX shell; on Windows PowerShell they work as printed unless they contain spaces.
