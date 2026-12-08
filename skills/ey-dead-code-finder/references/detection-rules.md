# Dead code detection rules

This table mirrors `RULES` in `scripts/dead_code.py`. A test checks that the two match.

| Rule | Candidate | Languages |
|---|---|---|
| EY-DC-001 | Unused function | Python, JS/TS |
| EY-DC-002 | Unused class | Python, JS/TS |
| EY-DC-003 | Unused export | JS/TS |
| EY-DC-004 | Unused file | Python, JS/TS |
| EY-DC-005 | Unused import | Python, JS/TS |

Severity is `low` for high- and medium-confidence candidates and `info` for low-confidence ones, so `--fail-on low` ignores the guesses. Every finding carries `kind`, `symbol`, `confidence` and `reason`.

## Python

The script parses every `.py` file with `ast` and builds one project-wide index of references: every name read, every attribute name (`obj.name`), every function parameter name (pytest fixtures) and every imported name. `pyproject.toml` entries such as `cli = "pkg.mod:main"` count as references too.

- **Unused function or class.** Only module-level definitions are checked (methods are not, because they are called through objects and overrides). A definition is a candidate when nothing outside its own body refers to its name. Dunder names, `main` and `test*` names in test files are skipped.
- **Unused import.** An imported name that is never used as a name in the same file. Lines with `# noqa` and `from __future__` imports are skipped, and so are names listed in `__all__`.
- **Unused file.** A module that no import (absolute or relative, matched on the dotted-name suffix so `src/` layouts work) refers to. Entry points are never reported: `__init__.py`, `__main__.py`, `conftest.py`, `setup.py`, `manage.py`, `wsgi.py`, `asgi.py`, `noxfile.py`, `fabfile.py`, test files, files with a `#!` line and files with an `if __name__ == "__main__":` guard. Definitions and imports inside an unused file are not reported separately.

| Situation | Confidence | Reason given |
|---|---|---|
| No reference anywhere | high | no references found anywhere in the project |
| Decorated (`@app.route`, `@pytest.fixture`, ...) | low | a framework or registry may call it |
| Listed in `__all__` | low | public API |
| Name appears in a string (not a docstring) | medium | may be used dynamically (`getattr`, config) |
| Defined in a package `__init__.py` | medium | may be public API |
| Unused import in `__init__.py` | low | often a re-export |
| Unused import inside `try:` | low | may be an availability check |
| Unused file inside a package (folder has `__init__.py`) | high | nothing imports it |
| Unused file outside a package | medium | it may be run directly |

## JavaScript and TypeScript

Comments are stripped, then regexes read the import/export graph:

- ESM: `import x from`, `import { a, b as c } from`, `import * as ns from`, `import 'side-effect'`, `import type`, dynamic `import('...')`, `export ... from`, `export * from`.
- CommonJS: `require('...')`, `const { a } = require('...')`, `require('...').a`, `module.exports = ...`, `module.exports = { a, b }`, `exports.a = ...`.
- Exports: `export function|class|const|let|var|type|interface|enum|namespace`, `export default`, `export { a, b as c }`.

Specifiers are resolved relative to the importing file, trying the extensions `.ts .tsx .js .jsx .mjs .cjs` and `index.*`, and mapping a `.js` specifier to its `.ts` source. Non-relative specifiers (including `@/` and `~/` aliases) are tried at the root and under `src/`; anything else is a package and is ignored. `tsconfig.json` paths are not read.

**Entry points** (never reported as unused files):
- Files named by any `package.json` `main`, `module`, `browser`, `types`, `typings`, `exports` or `bin`, or by a path in its `scripts` (for example `node tools/run.mjs`). Their exports are the public API and are not checked.
- Tests and stories (`*.test.*`, `*.spec.*`, `*.stories.*`, `__tests__/`, `tests/`, `e2e/`, `cypress/`), config files (`*.config.*`, `.xxxrc.js`, `setupTests.*`, `*.d.ts`), `index`, `main` or `server` files at the root or in `src/`, and files that start with `#!`.
- **Next.js** (when `next` is a dependency or `next.config.*` exists): everything under `pages/` or `src/pages/`; `app/**/page|layout|route|loading|error|not-found|template|default|...` files; `middleware.*` and `instrumentation.*`. Their exports are checked, but candidates are `low` confidence and known Next exports (`default`, `getServerSideProps`, `metadata`, `generateStaticParams`, `GET`, `POST`, ...) are skipped.
- **Angular** (when `@angular/core` is a dependency or `angular.json` exists): `*.module.ts`, `*.routes.ts`, `*-routing.module.ts`, `main.ts` and `polyfills.ts`. Unused exports in them are `low` confidence.

| Candidate | Confidence | Reason given |
|---|---|---|
| File not imported by any file and not an entry point | high | not imported and not an entry point |
| ...but its file name appears in another file | medium | possibly loaded dynamically or by config |
| Export that no file imports | high | no file imports this export |
| ...but the name appears in other files | medium | maybe via a barrel, string or dynamic access |
| ...but it is used inside its own file | medium | the `export` keyword may be unnecessary |
| Export in a framework convention file | low | the framework may use it |
| Top-level non-exported function or class never referenced in its file | high | declared but never referenced |
| Imported name never used in the file | high | never used |
| Unused `React` import | low | the classic JSX runtime needs React in scope |

A file imported with `import * as`, `export * from`, a dynamic `import()` or a whole `require()` counts as fully used: none of its exports are reported. Barrel files therefore hide unused exports behind them.

## What the script cannot see

- Code loaded by reflection, dependency injection, string-based routing, templates (Angular HTML, Jinja), serverless handler names in YAML, or other repositories that import this one as a library.
- Files excluded with `--exclude` (their imports are not seen, so their targets may look unused).
- JavaScript regex literals that contain quotes or `//` can confuse the comment stripper.

That is why the script only reports candidates: a person confirms each one before anything is deleted.
