# Repository map detection rules

This page describes what `scripts/repo_map.py` detects and how. Everything here is a heuristic based on file names, manifests and import statements. Nothing is built or executed.

## Files considered
- Files come from `git ls-files` (tracked plus untracked, not ignored) when git is available. Otherwise the script walks the tree and applies a simple `.gitignore` parser.
- The script always skips `.git`, `node_modules`, `vendor`, `dist`, `build`, `target`, `.venv`, `__pycache__`, `.sfdx`, `.sf`, `.ey-agents`, `coverage`, `.next` and `out`, plus generated or minified files (`*.min.js`, `*.map`, `*.lock`, `*-lock.json`, `*_pb2.py`, `*.g.cs`).
- Binary files and files over 2 MB are left out of the line counts.
- `--include` and `--exclude` globs (repeatable) narrow the set, for example `--include 'services/billing/**'`.

## Languages
Lines and files are counted per language by extension, for example `.py` Python, `.java` Java, `.kt/.kts` Kotlin, `.ts/.tsx` TypeScript, `.js/.jsx/.mjs/.cjs` JavaScript, `.cs` C#, `.cls/.trigger` Apex, and `.go`, `.rb`, `.php`, `.rs`, `.swift`, `.vue`, `.html`, `.css/.scss/.less`, `.sql`, `.sh`, `.ps1`, `.yml/.yaml`, `.json`, `.xml`, `.md`, `.tf`, plus `Dockerfile`. Files with other extensions count toward `summary.files` but not toward any language. The primary language is the one with the most lines.

## Directory tree
The tree lists directories up to `--depth` levels (default 3), each with the number of files beneath it. The markdown shows at most 150 directories, and the JSON lists all of them.

## Entry points
| Kind | Detected by |
|---|---|
| `spring-boot-application` | `@SpringBootApplication` in a `.java` or `.kt` file |
| `java-main` / `kotlin-main` | `public static void main(` / top-level `fun main(` |
| `python-main` | `if __name__ == "__main__":` |
| `django-manage` | a file named `manage.py` |
| `aspnet-program` | a file named `Program.cs` |
| `dotnet-main` | `static [async] <type> Main(` in a `.cs` file |
| `go-main` | `func main()` in a `.go` file |
| `npm-main` / `npm-bin` | `main` and `bin` in `package.json` |
| `npm-script` | the `start`, `dev` and `serve` scripts in `package.json` |
| `salesforce-dx-project` | `sfdx-project.json`, with its package directories |

One entry is reported per source file, using the first match in the order above, so a Spring Boot application class is reported as `spring-boot-application` rather than as `java-main`.

## Build and test commands
| Tool | Manifest | Commands |
|---|---|---|
| maven | `pom.xml` (top-most only; nested module POMs are skipped) | `mvn -B package`, `mvn -B test` (`./mvnw` when the wrapper exists) |
| gradle | `build.gradle(.kts)` (top-most only) | `gradle build`, `gradle test` (`./gradlew` when the wrapper exists) |
| npm / yarn / pnpm | every `package.json` | one command per script. The package manager comes from the lockfile next to it. Scripts are classed as `test*` = test, `build*` = build, `start/dev/serve` = run, `lint*` = lint, anything else = script |
| pytest | `pytest.ini`, `conftest.py`, `test_*.py`, `*_test.py`, `[tool.pytest…]` in `pyproject.toml`, `[tool:pytest]` in `setup.cfg`, `[pytest]` in `tox.ini` | `python -m pytest` from the repository root |
| dotnet | `*.sln`, or each `*.csproj` when there is no solution | `dotnet build`, plus `dotnet test` for the solution or for test projects (those referencing Microsoft.NET.Test.Sdk, xUnit, NUnit or MSTest) |
| sf | `sfdx-project.json` | `sf project deploy validate --source-dir <first package dir> --target-org <alias>`, `sf apex run test --test-level RunLocalTests` |

`cwd` in each command is the directory to run it from, relative to `--path`.

## Frameworks
| Framework | Evidence |
|---|---|
| spring-boot | `org.springframework.boot` in `pom.xml` or `build.gradle(.kts)` |
| react, angular, next, vue, express | `react`, `@angular/core`, `next`, `vue`, `express` in `package.json` dependencies or devDependencies (exact package name) |
| django, flask, fastapi | the package name as a whole word in `requirements*.txt`, `pyproject.toml`, `Pipfile`, `setup.py` or `setup.cfg` (`django-environ` doesn't count) |
| .net | any `*.csproj` or `*.sln` |
| salesforce-dx | `sfdx-project.json` |

Frameworks are detected from manifests only. A stray `import flask` in a script doesn't count.

## Module dependency graph
1. **Source roots.** Java and Kotlin files belong to their `…/src/main/java` or `…/src/main/kotlin` root. Python, JavaScript and TypeScript files belong to the deepest directory named `src`, `lib`, `app`, `packages` or `apps` that contains them, or else to the repository root. Non-JVM files under `src/main/` or `src/test/` (resources, web assets) are left out.
2. **Modules.** Inside each root, single-child directory chains are skipped (`com/acme/shop`), and each top-level directory below that is a module. Files sitting directly in that collapsed directory form a module of their own. Loose files at the repository root (`setup.py`, `manage.py`) are not a module. Module names are repository-relative POSIX paths, such as `src/main/java/com/acme/shop/orders` or `web/src/api`.
3. **Edges** come from import statements that resolve to a file in the repository:
   - JavaScript and TypeScript: relative `import … from './x'`, `export … from`, `import('./x')` and `require('./x')`, tried with the `.ts/.tsx/.js/.jsx/.mjs/.cjs/.vue` extensions and `/index.*`. Package imports (`'react'`) and path aliases (`@/x`) are ignored.
   - Python: `import a.b` and `from a.b import c`, matched against the dotted path of every Python file (so both `src/` layouts and root packages work), plus relative `from ..x import y`.
   - Java and Kotlin: `import com.acme.x.Y;`, `import static …` and `import com.acme.x.*;`, matched against the package directories under the JVM root.
   An edge counts the import statements between two modules. Imports within a module are not edges.
4. **Cap.** The Mermaid `graph LR` shows the `--max-nodes` largest modules (by file count, default 60) and the edges between them. `artifacts.modules[].in_graph` says which modules made the cut.

## Findings
| Rule | Severity | Meaning | What to do |
|---|---|---|---|
| EY-MAP-001 | low | Circular dependency between modules (a strongly connected group of two or more modules) | Mention it as design debt. Break it later by extracting shared code or inverting one dependency |
| EY-MAP-002 | info | Files exist but no test command was detected | Ask the team how tests are run and record it in REPO_MAP.md |

## Known limits
- Path aliases (`tsconfig` `paths`, webpack aliases), Python namespace tricks, Java same-package references without imports, and reflection or dependency injection wiring aren't resolved. The graph can miss edges, but it doesn't invent them.
- Go, C#, Ruby and other languages count toward the language breakdown and entry points, but they don't contribute modules to the dependency graph.
- Monorepo workspaces get one set of commands per `package.json`, which can be noisy. Narrow the run with `--include`.
