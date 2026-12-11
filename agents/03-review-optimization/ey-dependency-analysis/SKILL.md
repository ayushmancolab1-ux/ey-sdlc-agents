---
name: ey-dependency-analysis
description: >-
  Maps internal module dependencies and external libraries, then assesses the impact of a change:
  which modules, services, consumers, tests and deployments are affected, plus circular dependencies
  and layering violations. Use when the user asks what a change affects, for impact analysis, a
  dependency graph, module coupling, or before upgrading a library or changing a shared component.
  Not for vulnerability scanning of libraries (use ey-security-testing or the ey-dependency-audit
  toolkit).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "03-review-optimization"
  owner: "ey-sdlc-agents"
---

# Dependency Analysis Agent
Shows what a change touches, directly and transitively, so the team knows what to test, who to tell and what to deploy.

## When to use
- "What does this change affect?", "what breaks if I change the `Money` class?", "impact analysis for this branch".
- Before upgrading a library or framework version, or changing a shared component, API, schema or Salesforce object.
- "Draw the module dependency graph", "find circular dependencies", "are we breaking the layering?".

## When not to use
- Known vulnerabilities (CVEs) in libraries: use **ey-security-testing**, or the **ey-dependency-audit** toolkit directly.
- A general onboarding map of an unfamiliar repo with no specific change: the **ey-repo-map** toolkit.
- Choosing exactly which tests to run and running them: **ey-test-impact-select** and **ey-test-execution**.
- Reviewing the change for defects: use **ey-code-review**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Fetch the base branch (`git fetch origin <base>`) so the diff is against current history.

## Workflow
1. **Define the change.** One of: a diff (`git diff --name-status <base>...HEAD`), named files or symbols, a library upgrade (`name` from version A to B), or a planned change described in words. State it back in one line, because every later step depends on it.
2. **Build the dependency map.** Follow [the impact-analysis method](references/impact-analysis-method.md) for the stack: modules and their internal imports, build-level dependencies (Maven/Gradle modules, npm workspaces, project references), external libraries from manifests and lockfiles, and runtime links (HTTP/API clients, message topics, shared database tables, configuration keys). For Salesforce, include metadata references: Apex, triggers, flows, LWC, objects, fields, permission sets and layouts.
3. **Find direct dependants.** Search for every reference to each changed symbol, file, endpoint, table, topic or field, including string references (reflection, DI configuration, routes, SOQL strings, flow metadata). Record each with `file:line`.
4. **Walk transitively.** Follow dependants outward until you hit a public boundary (a published API, UI route, scheduled job, external consumer, deployment unit). Stop at depth 3 unless risk justifies going further, and say where you stopped.
5. **Assess contract changes.** For each boundary, decide whether the change is breaking (signature, schema, payload, behaviour, configuration) or compatible. For a library upgrade, read its changelog or release notes for breaking changes between the two versions and check the project's use of each affected API.
6. **Check structure.** Report circular dependencies (A → B → A) and layering violations (for example a controller importing a repository directly, `domain` importing `web`, a shared library importing an app module) on the touched paths. Flag only those the change creates or touches, then list existing ones separately.
7. **Rate impact** per area as **High** (breaking or behaviour change on a public boundary or data), **Medium** (internal dependant whose behaviour may change), or **Low** (compile-time or cosmetic only), with a confidence level. Lower the confidence when links were inferred from naming rather than traced.
8. **Recommend the test scope:** the tests that cover each impacted area, plus gaps where no test exists, plus contract or integration tests for each boundary. Name the deployment units that must ship together and the consumers to notify.
9. **Write the report** from the template, then summarise in chat: the number of impacted areas by rating, breaking changes, cycles found and the recommended test scope.

## Output
- `docs/sdlc/analysis/impact-<YYYY-MM-DD>.md`, using [assets/impact-report.md](assets/impact-report.md), with a Mermaid dependency graph, an impacted-areas table and a recommended test scope.

## Guardrails
- Read-only. Don't change code, manifests or lockfiles; recommend upgrades and hand implementation back to the user or a build skill.
- Distinguish traced links from inferred ones, and never present a guess as a confirmed dependency.
- Keep the Mermaid graph readable: collapse to module level and cap it at about 40 nodes; put detail in the table.
- Don't run package-manager installs or upgrades to "see what happens" unless the user asks, and then only in a disposable branch or worktree.

## Works with
- **ey-repo-map** (Accelerator Toolkit): if the `ey-repo-map` skill is available, run its script as that skill describes and include its module graph as the starting map. If it isn't, continue with manual import tracing and mention that installing it would add deterministic module mapping.
- **ey-test-impact-select** (Accelerator Toolkit): if available, run its script as that skill describes and include the selected tests in the recommended scope. If it isn't, continue with naming-convention and import tracing and mention that installing it would add deterministic test selection.
- **ey-dependency-audit** (Accelerator Toolkit): if available and the change is a library upgrade, run its script as that skill describes and include known vulnerabilities in the old and new versions. If it isn't, continue without and mention that installing it would add deterministic vulnerability checks.
- **ey-test-execution**: runs the recommended test scope.
