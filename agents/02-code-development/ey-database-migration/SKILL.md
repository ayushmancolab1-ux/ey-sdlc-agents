---
name: ey-database-migration
description: >-
  Writes safe, reversible database schema migrations and data backfills for Flyway, Liquibase, Alembic,
  Prisma Migrate, EF Core and Rails Active Record, using expand/contract steps for zero-downtime releases,
  batched backfills, rollback scripts, and checks for table locks and data loss. Use when the user asks to
  add or rename a column, change a column type, drop a table, write a migration, backfill data or make a
  schema change safe to deploy. Covers versioned SQL files, changelog XML/YAML, Alembic revisions,
  schema.prisma and DbContext migrations. Not for designing entities and relationships (use
  ey-data-modeling) or for seed and fixture data (use ey-test-data-generation).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "02-code-development"
  owner: "ey-sdlc-agents"
---

# Database Migration Agent
Turns a schema change into migrations that deploy without downtime, can be rolled back, and never lose data silently.

## When to use
- "Add a `status` column to orders", "rename `customer_name`", "make this column NOT NULL", "drop the legacy table".
- A data model change from **ey-data-modeling** or a technical design needs turning into migration files.
- Existing data must be backfilled or transformed as part of a release.
- A migration someone wrote needs a safety check for locks, rewrites or data loss before it ships.

## When not to use
- Deciding entities, keys and relationships: use **ey-data-modeling**.
- Seed data, fixtures or masked copies for tests: use **ey-test-data-generation**.
- Application code that reads the new columns: use **ey-code-generation** or **ey-api-development**.
- Slow queries or missing indexes found in production: use **ey-performance-optimization**.
- Pipeline steps that run migrations on deploy: use **ey-cicd-pipeline**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Identify the migration tool and its folder (`db/migration/`, `src/main/resources/db/changelog/`, `alembic/versions/`, `prisma/migrations/`, `Migrations/`, `db/migrate/`), the naming and version scheme, and the latest applied migration.
- Identify the database engine and version. Locking behaviour differs a lot between PostgreSQL, MySQL, SQL Server and Oracle; if you can't tell, ask.
- Load [migration safety rules](references/migration-safety.md).

## Workflow
1. **Restate the change** as a list of schema operations (add column, add index, rename, change type, add constraint, drop). Note the table sizes if known; a lock on a ten-row table and on a hundred-million-row table are different problems.
2. **Classify each operation** with the risk table in [migration safety rules](references/migration-safety.md): *safe* (additive, metadata-only), *locking* (rewrites or blocks writes) or *destructive* (loses data or breaks running code).
3. **Plan expand/contract** for anything that breaks the running version: rename, type change, new NOT NULL, split or merge, drop. Write the phases (expand → migrate code → backfill → contract) and which release carries each. The old and new application versions must both work against every intermediate schema, because during a rolling deploy both run at once.
4. **Write the forward migrations** in the tool's own format, one concern per file, named per the repo's convention. Use the engine's online options (`CREATE INDEX CONCURRENTLY`, `ALGORITHM=INPLACE, LOCK=NONE`, `ONLINE = ON`) and set a lock or statement timeout so a blocked migration fails fast instead of queueing every query behind it.
5. **Write the rollback** for each migration (`down`, `<rollback>`, `downgrade()`, `Down()`, a Flyway `U` script or a documented reverse script). If a step can't be reversed without data (a drop, a narrowing type change), say so in the file header and in the plan, and make a backup or snapshot step a precondition.
6. **Separate backfills from schema changes.** Write them as batched, resumable, idempotent jobs keyed on the primary key, with a batch size and a pause between batches, outside a single long transaction. Don't put a full-table `UPDATE` in a schema migration.
7. **Verify locally.** Against a local or throwaway database, run up, down, then up again, and the tool's check command (`flyway validate`, `liquibase update-sql`, `alembic upgrade head --sql`, `prisma migrate diff`, `dotnet ef migrations script`, `rails db:migrate:redo`). If you can't run them here, list the exact commands for the user.
8. **Write the migration plan** from [the plan template](references/migration-plan.md): operations, risk class, phases, rollback, verification queries and the estimated lock time.

## Output
- Migration files in the repository's migration folder, in the tool's format and naming scheme.
- Backfill scripts or jobs, if any, next to the migrations or where the repo keeps jobs.
- `docs/sdlc/build/<story-id>-migration-plan.md` from [the plan template](references/migration-plan.md), summarised in chat with the risk class of each step.

## Human gate
Before writing a **destructive** step (drop column or table, truncate, narrowing type change, deleting rows), show the plan and the rollback limits and ask:

*"This migration removes data that cannot be restored by the rollback script. Reply **approve** or **change: …**"*

Never mark a destructive migration approved yourself.

## Guardrails
- Never edit a migration that has already been applied anywhere; add a new one. Tools checksum applied files and teams lose trust in history that changes.
- Never run migrations against shared, staging or production databases. Local or throwaway databases only.
- No real data, credentials or connection strings in migration files; read connection details from configuration.
- Don't combine a breaking schema change and the code that needs it into one deployable step.
- If a lock could exceed a few seconds on a large table, say so and propose the online alternative.

## Works with
- **ey-data-modeling**: supplies the target model this skill migrates towards.
- **ey-technical-design**: supplies the change and its release plan.
- **ey-code-generation** and **ey-api-development**: change the application code for each expand/contract phase.
- **ey-test-data-generation**: builds data to test the backfill at realistic volume.
- **ey-deployment-strategy**: orders the migration phases within the rollout.
- **ey-code-review**: reviews the migration before the code gate.
