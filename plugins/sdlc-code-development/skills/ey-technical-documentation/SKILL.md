---
name: ey-technical-documentation
description: >-
  Writes and updates developer documentation kept alongside the code: READMEs, module and package guides,
  getting-started and onboarding guides, contributing guides, API reference generated from source or an
  OpenAPI file, and docstrings, JSDoc, JavaDoc or XML doc comments. Checks every command, path and example
  against the repository so the docs match the code. Use when the user asks to write or refresh a README,
  document a module, generate API docs, add docstrings, write an onboarding guide or fix stale docs.
  Works with Markdown, MkDocs, Docusaurus, Sphinx, TypeDoc and DocFX. Not for architecture decisions and
  ADRs (use ey-solution-architect), operational runbooks (use ey-runbook-authoring) or release notes and
  changelogs (use ey-release-notes).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "02-code-development"
  owner: "ey-sdlc-agents"
---

# Technical Documentation Agent
Writes the documentation a new developer needs to build, run and change the code, and keeps it true to the code.

## When to use
- "Write a README for this repo", "our setup docs are out of date", "document the payments module".
- "Generate API reference from the OpenAPI file", "add docstrings to the public functions in `utils/`".
- "Write an onboarding guide for new joiners", "add a CONTRIBUTING.md".
- A feature is built and its developer-facing docs need to catch up before the code gate.

## When not to use
- Architecture overviews, ADRs and technology choices: use **ey-solution-architect**.
- Low-level design for a feature that isn't built yet: use **ey-technical-design**.
- Operational runbooks, alerts and on-call procedures: use **ey-runbook-authoring**.
- Release notes and changelogs from commits: use **ey-release-notes**.
- Designing or changing the API contract itself: use **ey-api-development**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find the existing docs: `README.md`, `docs/`, `CONTRIBUTING.md`, a docs site config (`mkdocs.yml`, `docusaurus.config.*`, `conf.py`, `typedoc.json`, `docfx.json`) and the doc-comment style already used in the code.
- Load [doc templates](references/doc-templates.md) and the [docs quality checklist](references/docs-quality-checklist.md).

## Workflow
1. **Name the reader and the job.** A README answers "what is this and how do I run it"; a module guide answers "how do I change this safely"; an API reference answers "what exactly does this accept and return". Pick the doc type and its template from [doc templates](references/doc-templates.md). If the request mixes types, write separate docs and link them.
2. **Collect the facts from the code, not from memory.** Read manifests for the runtime and versions, build scripts for the real commands, config files and `.env.example` for settings, entry points for how it starts, and tests for usage examples. Record where each fact came from.
3. **Draft to the template.** Lead with what the reader needs first. Use short sections, numbered steps for procedures, tables for settings and parameters, and code blocks with a language tag. Explain *why* only where a reader would otherwise get it wrong.
4. **Generate reference material from the source of truth.** For APIs, render the reference from the OpenAPI or GraphQL schema (or wire up Redoc, TypeDoc, Sphinx autodoc or DocFX) instead of retyping it, so it can't drift. For doc comments, document public symbols only, in the language's convention (docstrings, JSDoc/TSDoc, JavaDoc, XML `///`), covering purpose, parameters, return value, errors raised and a short example where the usage isn't obvious.
5. **Verify every claim.** Run each setup, build and test command you document, if it can run here. Check every relative link and file path resolves. Where a command can't run here, mark it as not verified in your summary rather than guessing it works.
6. **Keep docs next to the code.** Put module guides in the module folder or `docs/`, link them from the README, and add any new page to the docs site navigation.
7. **Self-check** against the [docs quality checklist](references/docs-quality-checklist.md) and fix what fails.

## Output
- Markdown files or doc comments in the repository, in its existing structure and style.
- A chat summary: files written or changed, the sources each doc was built from, commands verified, and anything you could not verify.

## Guardrails
- Don't invent commands, flags, environment variables, endpoints or behaviour. If the code doesn't show it, ask or leave a clearly marked `TODO:` for the owner.
- No secrets, real hostnames, internal URLs, customer names or personal data in examples; use `example.com` and placeholder values.
- Don't change code behaviour while adding doc comments. Comments only.
- Don't delete existing docs without saying what replaced them.
- Prefer linking to a generated reference over copying it, so there is one source of truth.

## Works with
- **ey-solution-architect** and **ey-technical-design**: link their architecture and design docs from the README instead of repeating them.
- **ey-api-development**: supplies the OpenAPI or GraphQL schema the reference is built from.
- **ey-runbook-authoring**: owns operational docs; link to them from the README's operations section.
- **ey-release-notes** (Accelerator Toolkit): owns the changelog; link to it rather than writing release history here.
- **ey-repo-map** (Accelerator Toolkit): if the skill is available, run its script as that skill describes and use the map for the README's project-structure section. If it isn't, build the structure by hand and mention that installing it would make the map repeatable.
