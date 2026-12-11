---
name: ey-project-scaffolder
description: >-
  Scaffolds or aligns a repository or module to the approved project structure for its tech stack:
  folder layout, linters and formatters, pre-commit hooks, test setup, CI pipeline template, README and
  .ey-agents profile. Use when the user asks to bootstrap a project, set up a new service or module, add
  linting, formatting or CI, or align a repo to standards. Not for writing feature code (use
  ey-code-generation).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "01-discovery-design"
  owner: "ey-sdlc-agents"
---

# Project Scaffolding Agent
Sets up a new repository or module, or aligns an existing one, with the approved structure, linters, formatters, hooks, test setup and CI, without overwriting anything the team hasn't agreed to.

## When to use
- "Bootstrap a new Spring Boot / .NET / Node / Python / React / Angular / Salesforce DX project".
- "Set up a new service or module in this repo", "add linting and formatting", "add a CI pipeline".
- "Align this repo with our standards", "add pre-commit hooks", "set up the test runner".

## When not to use
- Writing feature or business code: use **ey-code-generation** (or **ey-ui-development**, **ey-api-development**).
- Fixing existing code to meet conventions: use **ey-coding-standards**.
- Deciding the architecture or technology: use **ey-solution-architect** first.
- Deploying Salesforce metadata: a human does that with the Salesforce CLI.

## Before you start
<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->
- Check that the working tree is clean (`git status`). If it isn't, say so, so the scaffold changes can be reviewed on their own.

## Workflow
1. **Detect the current state.** List the manifests (`pom.xml`, `build.gradle*`, `*.csproj`, `*.sln`, `package.json`, `angular.json`, `pyproject.toml`, `sfdx-project.json`), existing linter and formatter configs, `.editorconfig`, hook setup (`.husky/`, `.pre-commit-config.yaml`), test config, CI files (`.github/workflows/`, `azure-pipelines.yml`), `README.md` and `.ey-agents/profile.yaml`. Note the language and tool versions in use.
2. **Choose the stack template(s)** from `assets/stacks/`: [java-spring](assets/stacks/java-spring/README.md), [dotnet](assets/stacks/dotnet/README.md), [node-ts](assets/stacks/node-ts/README.md), [python](assets/stacks/python/README.md), [react](assets/stacks/react/README.md), [angular](assets/stacks/angular/README.md), [salesforce-dx](assets/stacks/salesforce-dx/README.md). Use the profile's `stack` first, then the manifests. A monorepo can use several stacks, one per folder. If nothing matches, ask; don't guess a stack.
3. **For a brand-new project, use the official generator for the app skeleton** (Spring Initializr, `dotnet new`, `npm create vite@latest`, `ng new`, `sf project generate`, `uv init`), and ask before running it because it may download packages. This skill adds the tooling around the skeleton; it doesn't hand-write framework boilerplate the generator already produces.
4. **Pick the CI system**: keep the one the repo already uses. If there is none, ask whether to use GitHub Actions (`ci-github-actions.yml` → `.github/workflows/ci.yml`) or Azure DevOps (`ci-azure-devops.yml` → `azure-pipelines.yml`).
5. **Show the plan as a tree** and wait for confirmation. Mark every path `[create]`, `[change]` or `[keep]`, and say where each file comes from:
   ```
   .
   ├── .editorconfig                [create]  stacks/node-ts/.editorconfig
   ├── eslint.config.mjs            [create]  stacks/node-ts/eslint.config.mjs
   ├── package.json                 [change]  add lint, format and test scripts
   ├── .github/workflows/ci.yml     [create]  stacks/node-ts/ci-github-actions.yml
   └── README.md                    [keep]    already has build and run sections
   ```
   Don't create or change anything until the user confirms the plan. They may drop items.
6. **Create the files from the templates.** Adjust versions, paths and names to the repo (Java or Node version, source folders, module names) rather than copying blindly; the stack README lists what to adjust.
7. **Never overwrite an existing file without showing a diff and getting a yes** for that file. For structured files (`package.json`, `pom.xml`, `pyproject.toml`, `Directory.Build.props`), merge the needed entries instead of replacing the file, and show the diff of the merge.
8. **Set up hooks and tests** as the stack README describes (for example, Husky and lint-staged, or `pre-commit`). Add new dev dependencies only after listing them and getting a yes.
9. **Create the profile and README if missing.** For the profile, suggest `npx github:<org>/ey-sdlc-agents init`; if the user prefers, write `.ey-agents/profile.yaml` with the detected `stack`, `standards.packs`, `testing`, `gates` and `paths`. For the README, add only the sections in [the scaffold checklist](references/scaffold-checklist.md) that are missing.
10. **Verify.** Run the format check, lint and test commands if the tools are installed. Report what passed, what failed and why. Don't "fix" existing code to make the new linters pass; list the violations and suggest **ey-coding-standards**.
11. **Summarise** in chat: files created, files changed (with diff confirmations), commands to run next, and any checklist item left open.

## Output
- The confirmed files in the target repository, created from `assets/stacks/<stack>/` (see each stack's README for its file list).
- A chat summary with the plan, what was created or changed, verification results and open items from [references/scaffold-checklist.md](references/scaffold-checklist.md).

## Guardrails
- Nothing is written before the plan is confirmed, and no existing file is overwritten without a diff and an explicit yes.
- Don't write feature code, sample business logic or demo endpoints.
- Don't add dependencies the user hasn't approved, and pin versions the repo already uses.
- Never put secrets, tokens or org credentials in CI files. Use the CI system's secret store and reference it by name.
- Don't change branch protection, repository settings or remote CI configuration.

## Works with
- **ey-coding-standards**: fixes existing code to pass the new linters and supplies the standards packs.
- **ey-solution-architect**: decides the stack and structure before a new service is scaffolded.
- **ey-code-health-scan** (Accelerator Toolkit): if the skill is available, run its script as that skill describes and include the baseline in the summary. If it isn't, continue without it and mention that installing it would add a deterministic code-health baseline.
- **ey-secrets-scan** (Accelerator Toolkit): if the skill is available, run its script as that skill describes and include the results, and suggest adding it to the pre-commit hook or CI. If it isn't, continue and mention that installing it would add deterministic secrets scanning.
