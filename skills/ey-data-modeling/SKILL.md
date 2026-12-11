---
name: ey-data-modeling
description: >-
  Designs conceptual, logical and physical data models from requirements: entities, attributes,
  relationships and cardinality drawn as Mermaid erDiagrams, normalisation to third normal form with any
  denormalisation justified, primary, foreign and natural keys, constraints and indexes, plus a data
  dictionary that classifies personal and sensitive fields and sets retention. Use when the user asks for
  a domain or enterprise data model, conceptual or logical model, data dictionary, normalisation review,
  key and index choices, or which fields hold PII. Covers relational databases (PostgreSQL, SQL Server,
  Oracle, MySQL), document stores and Salesforce objects. Not for writing migration scripts (use
  ey-database-migration) or a feature's full component and API design (use ey-technical-design).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "01-discovery-design"
  owner: "ey-sdlc-agents"
---

# Data Modeling Agent
Designs the data a system keeps, from business concepts down to tables or objects, with a data dictionary that says what every field means and how sensitive it is.

## When to use
- "Design the data model for the claims domain", "give me a conceptual and logical model".
- "Write a data dictionary", "which of these fields are personal data?".
- "Is this schema normalised?", "what should the keys and indexes be?".
- Several features or services share data and need one agreed model before technical design.

## When not to use
- Writing or running migration scripts, backfills or rollbacks: use **ey-database-migration**.
- A single feature's complete design (components, API contracts, sequence diagrams): use **ey-technical-design**, which can reuse this model.
- Choosing a database product or the overall architecture: use **ey-solution-architect**.
- Generating synthetic or masked data for tests: use **ey-test-data-generation**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Read the stories in `docs/sdlc/requirements/` and any architecture or ADRs in `docs/sdlc/design/`.
- Find the existing schema: migration folders (`db/migration`, `migrations/`, `prisma/schema.prisma`), JPA or EF entities, or Salesforce `objects/` metadata. Extend what exists; don't redesign it unasked.
- Note the target database from the profile or manifests, and the naming convention already used (snake_case tables, singular or plural).

## Workflow
1. **Conceptual model.** List the business entities and how they relate, in business terms, with no attributes or keys. Confirm the vocabulary with the user where the stories use different words for the same thing.
2. **Logical model.** Add attributes with logical types, identifiers and cardinality (one-to-one, one-to-many, many-to-many with an associative entity). Draw it as a Mermaid `erDiagram`.
3. **Normalise** to third normal form with [the modelling checklist](references/modeling-checklist.md). Where reads justify denormalisation (reporting, hot paths), keep it, but record the reason and how consistency is maintained.
4. **Physical model** for the target store: table or object names, column types, nullability, defaults, primary keys (surrogate or natural, with the reason), foreign keys with delete behaviour, unique and check constraints, and indexes tied to named query patterns. On Salesforce, use objects, fields, lookups versus master-detail, record types and sharing. For document stores, show the aggregate and embed-or-reference choices.
5. **Cross-cutting columns**: audit fields, soft delete, optimistic locking version, tenant ID, time zones (store UTC) and money (decimal with currency), following the repository's existing pattern.
6. **Data dictionary.** For every attribute: description, type, allowed values, source, owner, and a classification and retention from [the classification guide](references/modeling-checklist.md#data-classification).
7. **Privacy review.** List every personal or sensitive field, why it is needed (data minimisation), and which need encryption, masking in non-production or restricted access. Flag fields with no stated purpose for removal.
8. **Write the model** and summarise in chat: entity count, key decisions, denormalisations, PII fields and open questions.

## Output
- `docs/sdlc/design/data-model-<domain>.md`: conceptual, logical and physical models with Mermaid erDiagrams, design decisions, the data dictionary table and the privacy review.
- On request, the data dictionary as `docs/sdlc/design/data-dictionary-<domain>.csv`.

## Human gate
Data owners and the architect approve the model before migrations are written. Post the diagrams, decisions and PII list, then ask:

*"Data model for <domain>: reply **approve** or **request changes: …**"*

## Guardrails
- Don't write DDL migration files or alter a database; hand the approved physical model to ey-database-migration.
- Don't invent attributes the requirements don't need; record candidates as open questions.
- Never use real personal data in examples; use obviously fictional values.
- Don't downgrade a field's classification to simplify handling; raise it as a question instead.

## Works with
- **ey-requirements-analyst**: supplies the stories and business vocabulary.
- **ey-solution-architect**: sets the data stores and boundaries the model fits into.
- **ey-technical-design**: reuses this model in feature designs and API contracts.
- **ey-database-migration**: turns the approved physical model into migrations.
- **ey-threat-modeling**: uses the PII classification to find data stores worth protecting.
- **ey-test-data-generation**: generates synthetic data that respects the dictionary.
