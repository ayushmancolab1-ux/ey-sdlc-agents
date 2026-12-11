# Documentation templates

Pick the template for the reader's job. Delete sections that don't apply rather than leaving them empty.

## README (repository root)

```markdown
# <Project name>
<One or two sentences: what it does and who uses it.>

## Quick start
1. Prerequisites: <runtime and version from the manifest, tools>
2. Install: `<command from the build files>`
3. Configure: copy `.env.example` to `.env` and set the values in [Configuration](#configuration)
4. Run: `<command>` then open <local URL or how to call it>
5. Test: `<command>`

## Configuration
| Setting | Required | Default | Description |
|---|---|---|---|

## Project structure
<Short tree of top-level folders with one line each.>

## Development
<Branching, code style, how to run linters, how to add a migration, where docs live.>

## Further reading
- Architecture: <link>
- API reference: <link>
- Runbooks: <link>
- Changelog: <link>
```

## Module or package guide

```markdown
# <Module name>
<What this module is responsible for, and what it is not.>

## Key concepts
<Domain terms and the main types, each in one line.>

## How it fits
<Who calls it, what it calls, and the data it owns. Link the design doc.>

## Making changes
<Where to add a new rule or handler, the tests to update, pitfalls a new developer hits.>

## Public interface
<Link to generated reference, or a short table of entry points.>
```

## Onboarding guide

```markdown
# Onboarding: <team or system>
## Day 1: access and setup
## Day 2–3: run it, make a small change, open a PR
## The system in ten minutes
## Who to ask and where (team channels, not personal contacts)
## Glossary
```

## API reference page
- Generated from the schema where possible (Redoc or Swagger UI for OpenAPI, GraphQL docs generator, TypeDoc, Sphinx autodoc, DocFX).
- If written by hand, each operation has: method and path, purpose, auth, parameters table, request example, response examples per status code, errors.

## Doc comment conventions

| Language | Style | Must cover |
|---|---|---|
| Python | Docstring (the repo's Google, NumPy or reST style) | Summary line, Args, Returns, Raises |
| TypeScript / JavaScript | TSDoc / JSDoc `/** */` | Summary, `@param`, `@returns`, `@throws` |
| Java | JavaDoc | Summary sentence, `@param`, `@return`, `@throws` |
| C# | XML `///` | `<summary>`, `<param>`, `<returns>`, `<exception>` |
| Apex | ApexDoc | `@description`, `@param`, `@return` |

Document public symbols only. The summary line says what the symbol does, not how.
