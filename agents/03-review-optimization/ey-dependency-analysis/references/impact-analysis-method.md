# Impact-analysis method

Goal: from a change, find every affected module, consumer, test and deployment unit, with evidence. Work outward in rings: the change itself → direct dependants → transitive dependants → boundaries.

## 1. Pin down the change

```bash
git fetch origin main
git diff --name-status origin/main...HEAD          # files added, modified, deleted, renamed
git diff --stat origin/main...HEAD                 # size per file
git diff -U0 origin/main...HEAD -- path/to/File    # exact changed lines
```

Turn file changes into **changed symbols**: classes, functions, exported names, endpoints, DB tables and columns, message topics, configuration keys, Salesforce objects and fields. Impact follows symbols, not files.

For a library upgrade, record: package, from-version, to-version, direct or transitive, and which modules declare it.

## 2. Build the map per stack

### Java (Maven / Gradle)
- Module graph: `mvn -q dependency:tree -DoutputType=text` or `gradle :app:dependencies --configuration runtimeClasspath`; multi-module structure from the root `pom.xml` `<modules>` or `settings.gradle`.
- Why a library is present: `mvn dependency:tree -Dincludes=group:artifact` / `gradle dependencyInsight --dependency <name>`.
- Code references: search `import com.example.orders.Money` and simple-name uses; Spring wiring via `@Autowired`, constructor injection, `@Bean` methods, `application*.yml` keys, `@Value("${...}")`.
- Optional deterministic tools if present: `jdeps -verbose:package`, ArchUnit tests.

### JavaScript / TypeScript
- Workspaces: `package.json` `workspaces`, `pnpm-workspace.yaml`, Nx/Turborepo project graphs (`npx nx graph --file=graph.json` if Nx is used).
- Why a library is present: `npm ls <name>`, `pnpm why <name>`, `yarn why <name>`.
- Code references: `import ... from './money'`, `require()`, dynamic `import()`, path aliases in `tsconfig.json` `paths`, barrel files (`index.ts`) that re-export.
- Optional tools: `npx madge --circular --extensions ts,tsx src/`, `npx depcruise src --output-type text`.

### Python
- `pipdeptree -p <name>` / `pipdeptree -r -p <name>` (reverse), `poetry show --tree`.
- Code references: `import x`, `from x import y`, string imports in settings (Django `INSTALLED_APPS`, Celery task names).
- Optional tools: `pydeps`, `import-linter` contracts for layering.

### .NET
- `dotnet list package --include-transitive`, `<ProjectReference>` in `*.csproj`, solution file.
- DI registrations in `Program.cs` / `Startup.cs`.

### Salesforce DX
- `sfdx-project.json` package directories; metadata under `force-app/main/default/`.
- Apex references: class names in other classes, triggers, tests and Visualforce; `@AuraEnabled` methods referenced by LWC (`import x from '@salesforce/apex/Class.method'`) and Aura.
- Field and object references: SOQL strings, `Schema.SObjectType` usage, flows (`*.flow-meta.xml`), validation rules, formula fields, layouts, record pages (`*.flexipage-meta.xml`), permission sets and profiles, reports.
- LWC to LWC: `<c-child>` in templates and `import ... from 'c/child'`.
- Search all of `force-app/` as text for the API name (`Discount__c`), because many references live in XML metadata, not code.

### Runtime and cross-repo links (all stacks)
- HTTP: OpenAPI specs, client classes, base URLs in config; search other repos the user names for the endpoint path.
- Messaging: topic or queue names in producers and consumers.
- Database: tables and columns shared by more than one service; views, stored procedures, ETL jobs.
- Configuration: feature flags and keys read in more than one place.
- Infrastructure: Dockerfiles, Helm charts, pipeline files that build or deploy the changed module.

## 3. Trace dependants

For each changed symbol:
1. Search exact references (`grep -rn --include=*.java "OrderService"`, IDE "find usages" if available).
2. Search string references (configuration, reflection, metadata, templates).
3. Record each hit with `file:line` and whether it was **traced** (seen the call) or **inferred** (naming, convention).
4. Repeat for each dependant up to depth 3, or until a boundary.

**Boundaries** (stop and assess the contract here): public REST/GraphQL/SOAP APIs, UI routes and screens, scheduled jobs and batch, message topics, published libraries, database schemas shared with other systems, Salesforce managed-package globals and external integrations.

## 4. Classify contract changes

| Change | Usually |
|---|---|
| Removed or renamed public symbol, endpoint, field, column, topic | Breaking |
| New required parameter, field or header | Breaking |
| Type or format change (int → string, date format, enum value removed) | Breaking |
| Behaviour change behind the same signature (validation, defaults, ordering, rounding) | Breaking for consumers that rely on it; treat as High until confirmed |
| New optional parameter, new endpoint, new enum value | Compatible (but enum additions can break exhaustive switches in consumers) |
| Internal refactor with identical behaviour | Compatible |

Library upgrades: major versions are presumed breaking. Read the release notes between the versions, list removed or deprecated APIs, then search the project for each. Check peer-dependency and runtime requirements (Java/Node/Python version, Salesforce API version).

## 5. Structure checks

- **Cycles:** module A depends on B and B on A, directly or through a chain. They block independent deployment and testing. Report the cycle path.
- **Layering:** compare imports to the intended layers (from ADRs in `docs/sdlc/architecture/`, an ArchUnit/import-linter config, or the common default):
  - `web/controller → service → repository/domain`, never backwards, and controllers never call repositories directly.
  - `domain` imports no framework, web or persistence code.
  - Shared libraries never import application modules.
  - Salesforce: triggers delegate to handler classes; LWC talk to Apex through a service/controller class, not to selector classes directly.
- Report new violations introduced by this change first, then existing ones on touched paths.

## 6. Rate impact

| Rating | When | Example |
|---|---|---|
| **High** | Breaking change at a boundary; data shape change; security or money behaviour change; deployment ordering required | Column renamed that a reporting job reads |
| **Medium** | Internal dependant whose behaviour may change; shared component used by several features | Shared validator now rejects empty strings |
| **Low** | Compile-time only, or cosmetic | Renamed private helper |

Confidence: **high** traced end to end; **medium** traced in part; **low** inferred from naming or convention only.

## 7. Recommend the test scope

For each impacted area list: the existing tests that cover it (by naming convention `FooTest`, `foo.test.ts`, `test_foo.py`, `Foo_Test.cls`, and by import), the gaps (no test found), and the boundary tests needed (contract tests, API tests, end-to-end journeys, Salesforce validation deploy with specified tests). Order the scope: fastest high-value tests first, then integration, then end-to-end.

## 8. Mermaid conventions

```mermaid
graph LR
  classDef changed fill:#ffe600,stroke:#2e2e38,color:#2e2e38
  classDef high stroke:#d32f2f,stroke-width:3px
  classDef medium stroke:#f57c00,stroke-width:2px
  Money[shared/Money]:::changed --> Pricing[pricing]:::high
  Money --> Orders[orders]:::medium
  Orders --> OrdersAPI[[REST /orders]]:::high
  Pricing --> Reports[reports job]
```

- Module level, left to right, about 40 nodes at most.
- Mark changed nodes, colour by impact, and draw boundaries as `[[double brackets]]`.
- Use a dashed arrow (`-.->`) for inferred links and label cycles.
