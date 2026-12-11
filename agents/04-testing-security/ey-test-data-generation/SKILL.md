---
name: ey-test-data-generation
description: >-
  Generates synthetic test data from database schemas, ORM models, JSON Schema or OpenAPI definitions,
  and masks or pseudonymises production-like extracts so no real personal data reaches a test
  environment. Keeps referential integrity across tables, covers boundary and edge-case values, and
  makes data sets reproducible with fixed seeds. Use when the user asks for test data, seed data,
  fixtures, factories, a data generator, anonymised or masked data, or a large data set for a load test.
  Outputs SQL seed scripts, CSV or JSON fixtures, Faker, factory_boy, Fishery or Instancio factories, and
  Salesforce data plans. Not for writing the test cases themselves (use ey-test-case-generation) or for
  schema migrations (use ey-database-migration).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "04-testing-security"
  owner: "ey-sdlc-agents"
---

# Test Data Generation Agent
Produces realistic, schema-valid test data that is reproducible and contains no real people's information.

## When to use
- "Generate seed data for the orders and customers tables", "write factories for these models".
- "We need 500k realistic orders for a load test", "give me edge-case fixtures for the address parser".
- "Mask this schema so we can copy prod-like data to test" (masking rules and scripts, not the copy itself).
- A test suite or demo environment needs consistent data across services.

## When not to use
- Writing the unit, integration or end-to-end test cases: use **ey-test-case-generation**.
- Schema changes or backfills: use **ey-database-migration**.
- Designing the entities and relationships: use **ey-data-modeling**.
- Writing the load test scripts that consume the data: use **ey-performance-testing**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find the source of truth for the shape of the data: migrations or DDL, ORM entities, `schema.prisma`, JSON Schema, OpenAPI components, Salesforce object metadata. Find existing fixtures, factories or seed scripts and the libraries already declared (Faker, factory_boy, Fishery, Instancio, Bogus, Snowfakery).
- Load the [masking and synthetic data rules](references/masking-techniques.md) and the [edge-case catalogue](references/edge-case-catalogue.md).

## Workflow
1. **Agree the purpose and volume.** Unit fixtures (a handful of precise records), integration seeds (a consistent small world), edge-case sets (targeted invalid and boundary values) or volume data (thousands to millions of rows for performance tests). Each needs a different generator.
2. **Model the schema.** List tables or types, keys, foreign keys, unique and check constraints, enums, nullability, and value distributions that matter (for example 80% of orders are `COMPLETED`). Order generation parents before children.
3. **Classify sensitive fields** using the categories in [masking rules](references/masking-techniques.md): direct identifiers, quasi-identifiers, sensitive attributes, free text. Every such field gets a synthetic generator or a masking rule; none is copied through.
4. **Choose the generator** that fits the repo: a factory in the existing test library for fixtures; a seeded Faker or Snowfakery script for seeds and volume; SQL `INSERT` or `COPY` files when the tests load data directly. Fix the random seed so every run produces the same data.
5. **Add edge cases on purpose** from the [edge-case catalogue](references/edge-case-catalogue.md): boundaries, empty and maximum lengths, Unicode and right-to-left text, time zones and leap days, money rounding, and invalid records for negative tests, each labelled with what it exercises.
6. **Keep the data consistent.** Foreign keys resolve, unique keys don't collide, derived values (totals, counts, status transitions) match their parts, and dates follow business order (created ≤ updated ≤ closed).
7. **For masking production-like data**, write the masking rules and the script only. Use deterministic pseudonymisation (keyed hash) where joins across tables must survive, and format-preserving substitution where validation needs a real-looking format. Don't receive, open or move the real extract yourself.
8. **Verify.** Load the data into a local database or run the factories in a test, check constraint violations and row counts, and run a sample query per table. Then summarise.

## Output
- Factories, seed scripts or fixture files where the repo keeps them (`src/test/resources/`, `tests/fixtures/`, `prisma/seed.ts`, `db/seeds/`, `data/`).
- For volume data, the generator script and its parameters, not millions of rows committed to git.
- A short data-set note in chat: purpose, seed, row counts per entity, edge cases included, and the masking rule for each sensitive field.

## Human gate
If the user offers real customer, employee or patient data, or asks to copy production data, stop and ask:

*"I won't read or copy real personal data. I can write masking rules and a script your data team runs inside the approved environment, or generate an equivalent synthetic set. Which do you want?"*

## Guardrails
- Never copy, paste, open or commit real personal data, even "just a few rows". Generate it.
- Synthetic contact data uses reserved ranges: `example.com`/`example.org` email domains, fictional phone ranges (for example UK `07700 900000`–`900999`, US `555-0100`–`0199`), and payment test card numbers from the processor's documentation.
- Don't generate values that collide with real identifiers (valid national ID numbers, real IBANs); use formats documented as test values or mark them clearly invalid.
- Keep generators deterministic (fixed seed) so failing tests are reproducible.
- No secrets or real credentials in fixtures; test users get generated passwords read from configuration.

## Works with
- **ey-data-modeling**: supplies the entities, keys and constraints.
- **ey-test-case-generation**: consumes the fixtures and factories in its tests.
- **ey-performance-testing**: consumes the volume data and parameter files.
- **ey-database-migration**: uses volume data to rehearse backfills.
- **ey-security-testing**: checks that test environments hold no unmasked personal data.
- **ey-secrets-scan** (Accelerator Toolkit): if the skill is available, run its script as that skill describes over the generated files before committing. If it isn't, check by hand and mention that installing it would add deterministic secret detection.
