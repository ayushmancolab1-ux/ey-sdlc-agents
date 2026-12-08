# Project profile (`.ey-agents/profile.yaml`)

Every agent and toolkit script reads this file from the repository root. Create it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init` (detects the stack; `--yes` accepts the defaults) and commit it. Without a profile, agents infer the stack from manifests and say so; they never block.

| Key | Meaning | Used by |
|---|---|---|
| `project.name`, `project.domain` | Display name and business domain | Requirements, architecture, release notes |
| `stack.languages`, `stack.frameworks`, `stack.datastores` | The tech stack | Pack selection, code generation, scaffolder, test frameworks |
| `stack.platform` | e.g. `[azure]`, `[salesforce]` | Orchestrator adds Salesforce steps; deployment agents |
| `stack.salesforce.api_version`, `default_org_alias` | Salesforce defaults | Salesforce agents and toolkits |
| `standards.packs` | Standards packs to load from `ey-coding-standards/references/packs/` (`hcl-general`, `java-spring`, `dotnet`, `javascript-typescript`, `python`, `salesforce-apex-lwc`, `security-owasp`) | All build and review agents |
| `standards.overrides` | Project rules file; it wins over the packs | All build and review agents |
| `testing.unit`, `frontend`, `e2e`, `coverage_threshold` | Test frameworks and the coverage bar | Test generation and execution, coverage-gap report |
| `gates.enabled` | Any of `story`, `design`, `code`, `release` | Orchestrator; a disabled gate is logged, never silently skipped |
| `gates.approvers` | Names or roles shown in gate prompts | Orchestrator |
| `paths.src`, `tests`, `docs`, `reports` | Where code lives and where artefacts and reports go (must stay inside the repository) | All |
| `integrations.issue_key_pattern` | Regex for story keys, e.g. `[A-Z]+-\d+` | Traceability matrix, release notes |
| `code_health.*` | `cc_warn`, `cc_high`, `function_lines`, `file_lines`, `min_dup_lines` | ey-code-health-scan |

Precedence: `standards.overrides` (project rules) → standards packs → general practice. Toolkit flags on the command line override profile values.

The template is [`shared/templates/profile.yaml`](../shared/templates/profile.yaml). Zips ship it as `.ey-agents/profile.template.yaml` so unzipping never overwrites an existing profile.
