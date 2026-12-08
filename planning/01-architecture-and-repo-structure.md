# 01 · Architecture, Repository Structure and Conventions

## 1. Design principles

1. **One source, many coding agents.** Every agent is a standard Agent Skill (`SKILL.md` plus optional `scripts/`, `references/` and `assets/`). We never maintain a separate copy per tool. Installing a skill only changes which folder it lands in.
2. **Portable first.** Frontmatter uses only fields from the open spec (`name`, `description`, `license`, `metadata`, plus `compatibility` where needed). Tool-specific extras such as Claude's `disable-model-invocation` or `allowed-tools` are **not used in v1**, because they behave differently across tools.
3. **Progressive disclosure.** `SKILL.md` stays under 300 lines and roughly 5k tokens. Checklists, standards packs and templates go in `references/` and `assets/`, one level deep, and load only when needed.
4. **Configurable without forking.** Project-specific behaviour (tech stack, HCL standards pack, gates, paths) comes from a **project profile** in the consuming repo (`.ey-agents/profile.yaml`), not from editing skills.
5. **Humans approve every gate.** Agents produce artefacts and recommendations. Gate transitions, deployments and destructive actions always need a person's explicit approval in chat.
6. **Deterministic where it matters.** Anything that must be repeatable (scans, parsing, metrics, manifests) is a Python script in a Toolkit. The skill tells the agent to run it with `--help` first and then act on its JSON output.
7. **Generated artefacts are reproducible.** The registry, zips, Claude plugins and site data are produced by the build tools. CI fails if committed generated files drift from a fresh build.

## 2. Architecture overview

```
                    ┌──────────────────────────────┐
                    │  agents/<phase>/<agent>/     │  19 Launchpad agents (source)
                    │  toolkits/<kit>/<skill>/     │  15 Toolkit skills (source)
                    │  catalog.yaml (metadata)     │  phases, kits, bundles, card text
                    └──────────────┬───────────────┘
                                   │  tools/build (validate → registry → package)
        ┌──────────────┬───────────┼──────────────┬────────────────────┐
        ▼              ▼           ▼              ▼                    ▼
  dist/registry.json  dist/       plugins/ +     site/ (Astro)        Compatible as-is with
  (index + sha256)    downloads/  .claude-plugin/ reads registry,     `npx skills add` and
                      *.zip       marketplace.json bundle builder      `gh skill install`
        │                                │              │
        ▼                                ▼              ▼
  ey-agents CLI ──► installs into .claude/ .github/ .agents/ .vibes/  (+ writes .ey-agents/profile.yaml)
```

### Four install channels (all fed by the same `skills/` folder)

| Channel | Who it's for | Command / action |
|---|---|---|
| **Launchpad website** | Everyone; best for discovery | Pick coding agent → tick agents → "Download bundle" (zip already laid out for that tool) or "Copy install command" |
| **`ey-agents` CLI** | Developers; multiple tools; keeping skills updated | `npx github:<org>/ey-sdlc-agents add ey-code-review ey-test-case-generation --tool claude,copilot` |
| **Claude Code plugin marketplace** | Claude Code users who want `/plugin` management | `/plugin marketplace add <org>/ey-sdlc-agents` then `/plugin install sdlc-review@ey-sdlc-agents` |
| **Standard ecosystem CLIs** | Zero-setup fallback | `gh skill install <org>/ey-sdlc-agents ey-code-review` or `npx skills add <org>/ey-sdlc-agents --skill ey-code-review -a claude-code` |

Private repositories work on every channel because each one uses the developer's existing git or GitHub credentials.

## 3. Repository structure

Repo name: **`ey-sdlc-agents`** (the GitHub org is a placeholder until you supply it). The local root is this `SDLC/` folder.

```
ey-sdlc-agents/
├── README.md                         # what it is, quick install per tool, link to site
├── CLAUDE.md                         # conventions for Claude Code working IN this repo
├── AGENTS.md                         # same conventions for other agents (short; points to CLAUDE.md)
├── LICENSE                           # proprietary / internal-use notice (placeholder text, confirm with legal)
├── CONTRIBUTING.md                   # how to add a skill: authoring guide, PR checklist
├── SECURITY.md                       # how to report issues; script safety policy
├── CHANGELOG.md                      # repo-level release notes
├── catalog.yaml                      # SINGLE SOURCE for display metadata (see §5)
├── package.json                      # root: "bin": {"ey-agents": "cli/bin/ey-agents.js"}; workspaces: cli, site
├── pyproject.toml                    # Python tooling for scripts/tests (ruff, pytest config); no runtime deps
│
├── agents/                           # ← SOURCE: SDLC Agent Launchpad, grouped by phase like the catalogue slide
│   ├── 00-orchestration/
│   │   └── ey-sdlc-orchestrator/
│   │       ├── SKILL.md
│   │       ├── references/gate-checklists.md
│   │       └── assets/journey-template.md
│   ├── 01-discovery-design/
│   │   ├── ey-requirements-analyst/
│   │   ├── ey-solution-architect/
│   │   ├── ey-technical-design/
│   │   └── ey-project-scaffolder/
│   ├── 02-code-development/
│   │   ├── ey-code-generation/        # Code Generation Agent
│   │   ├── ey-ui-development/         # UI Development Agent
│   │   ├── ey-api-development/        # API Development Agent
│   │   └── ey-coding-standards/       # Coding Standards Agent
│   │       ├── SKILL.md
│   │       └── references/packs/      # standards packs (hcl-general, java, dotnet, js-ts, python, apex-lwc)
│   ├── 03-review-optimization/
│   │   ├── ey-code-review/            # Code Review Agent
│   │   ├── ey-code-optimization/      # Code Optimization Agent
│   │   ├── ey-performance-optimization/
│   │   └── ey-dependency-analysis/
│   ├── 04-testing-security/
│   │   ├── ey-test-case-generation/
│   │   ├── ey-test-execution/
│   │   ├── ey-defect-resolution/
│   │   └── ey-security-testing/
│   └── 05-release/
│       ├── ey-release-readiness/
│       └── ey-salesforce-deployment/
│
├── toolkits/                         # ← SOURCE: Agent Accelerator Toolkits, grouped by kit
│   ├── code-quality/
│   │   ├── ey-code-health-scan/
│   │   │   ├── SKILL.md
│   │   │   ├── scripts/
│   │   │   │   ├── code_health.py     # entry point (argparse, --help, --format md|json)
│   │   │   │   └── _ey_common.py      # VENDORED from shared/python (do not edit here)
│   │   │   └── references/thresholds.md
│   │   └── ey-dead-code-finder/
│   ├── security-compliance/
│   │   ├── ey-secrets-scan/
│   │   ├── ey-dependency-audit/
│   │   └── ey-sbom-generate/
│   ├── test-intelligence/
│   │   ├── ey-coverage-gap-report/
│   │   ├── ey-test-impact-select/
│   │   └── ey-flaky-test-detector/
│   ├── architecture-api/
│   │   ├── ey-repo-map/
│   │   └── ey-openapi-diff/
│   ├── salesforce/
│   │   ├── ey-apex-static-scan/
│   │   ├── ey-sf-metadata-inventory/
│   │   └── ey-sf-deploy-validate/
│   └── delivery-governance/
│       ├── ey-release-notes/
│       └── ey-traceability-matrix/
│
├── skills/                           # GENERATED, committed: FLAT copy of every agent + toolkit skill
│   ├── ey-code-review/ …             # install-ready; what gh skill / npx skills / Copilot discover
│   └── …                             # never edit by hand; tools/flatten.py rebuilds it
│
├── shared/                           # authored once, synced INTO skills by tools/sync
│   ├── python/
│   │   ├── _ey_common.py             # report envelope, CLI flags, SARIF writer, profile loader, path ignores
│   │   └── _ey_parsers.py            # lockfile/manifest parsers (used by dependency-audit + sbom-generate)
│   ├── standards-packs/              # canonical copies → synced to ey-coding-standards/references/packs
│   │   ├── hcl-general.md            # "REPLACE WITH HCL OFFICIAL" banner until real guidelines supplied
│   │   ├── java-spring.md
│   │   ├── dotnet.md
│   │   ├── javascript-typescript.md
│   │   ├── python.md
│   │   ├── salesforce-apex-lwc.md
│   │   └── security-owasp.md
│   ├── snippets/
│   │   └── project-context.md        # standard "Before you start" block inserted into every SKILL.md
│   └── templates/
│       ├── profile.yaml              # template written by `ey-agents init`
│       └── skill-template/           # SKILL.md skeleton for new skills
│
├── evals/                            # trigger and behaviour evals per skill (not shipped to users)
│   └── <skill-name>.yaml             # should_trigger[], should_not_trigger[], scenario checks
│
├── tests/                            # not shipped to users
│   ├── skills/<skill-name>/          # pytest suites + fixtures for toolkit scripts
│   ├── tools/                        # tests for build tools
│   └── cli/                          # CLI integration tests (temp repos, all 5 targets)
│
├── tools/                            # build tooling (Python, stdlib only)
│   ├── validate.py                   # spec + house-rule validation (see §8)
│   ├── sync.py                       # vendors shared/python + shared/standards-packs + snippets into agents/ and toolkits/
│   ├── flatten.py                    # agents/ + toolkits/ → flat skills/ (generated, committed)
│   ├── build_registry.py             # → dist/registry.json
│   ├── build_downloads.py            # → dist/downloads/{skill|bundle}/{tool}/*.zip
│   ├── build_plugins.py              # → plugins/* + .claude-plugin/marketplace.json
│   └── build_all.py                  # runs the whole pipeline; used by CI and `npm run build`
│
├── plugins/                          # GENERATED, committed (the Claude marketplace needs files in repo)
│   ├── sdlc-full-journey/
│   │   ├── .claude-plugin/plugin.json
│   │   └── skills/…                  # copies of member skills
│   ├── sdlc-discovery-design/
│   ├── sdlc-code-development/
│   ├── sdlc-review-optimization/
│   ├── sdlc-testing-security/
│   ├── sdlc-release/
│   ├── salesforce-delivery-pack/
│   └── toolkit-<kit-id>/             # one per Accelerator Toolkit
├── .claude-plugin/
│   └── marketplace.json              # GENERATED; name: "ey-sdlc-agents"
│
├── cli/                              # ey-agents CLI: plain ESM JavaScript, Node ≥ 18, ZERO dependencies, no build step
│   ├── bin/ey-agents.js
│   ├── src/
│   │   ├── commands/{add,remove,list,update,init,doctor,bundle}.js
│   │   ├── targets.js                # tool → project/global path map + dedupe rules (§7)
│   │   ├── source.js                 # fetches repo via sparse git clone into ~/.cache/ey-agents
│   │   ├── registry.js               # reads dist/registry.json (or builds index from skills/ when missing)
│   │   ├── lockfile.js               # .ey-agents/lock.json
│   │   └── markers.js                # idempotent marker-block edits to AGENTS.md / CLAUDE.md / copilot-instructions
│   └── README.md
│
├── site/                             # Launchpad website (Astro, static output)
│   ├── astro.config.mjs
│   ├── src/
│   │   ├── data/                     # registry.json copied in at build
│   │   ├── layouts/Base.astro
│   │   ├── pages/index.astro         # Launchpad + Toolkits
│   │   ├── pages/agents/[name].astro # agent detail
│   │   ├── pages/toolkits/[kit].astro
│   │   ├── pages/install.astro       # install guide per tool
│   │   ├── components/               # see 04-launchpad-site-spec.md
│   │   └── styles/tokens.css         # EY design tokens
│   └── public/
│       ├── brand/ey-logo.svg         # COPIED from planning/reference/brand (official asset only)
│       ├── brand/agent-icons/*.svg   # COPIED from planning/reference/brand/agent-icons
│       └── downloads/                # zips copied from dist at build
│
├── docs/
│   ├── authoring-guide.md            # how to write a great skill (descriptions, workflows, evals)
│   ├── install/{claude-code,github-copilot,codex,antigravity,agentforce-vibes}.md
│   ├── project-profile.md            # every profile.yaml field explained
│   ├── architecture.md               # condensed version of this document
│   └── governance.md                 # ownership, review, versioning, deprecation
│
├── planning/                         # THIS planning pack (kept for traceability)
├── dist/                             # GENERATED, gitignored (published by CI)
└── .github/
    ├── CODEOWNERS
    ├── PULL_REQUEST_TEMPLATE.md
    ├── ISSUE_TEMPLATE/{new-skill.yml,bug.yml}
    └── workflows/
        ├── ci.yml                    # validate, lint, pytest, CLI tests, generated-files drift check, site build
        ├── release.yml               # on tag v*: build_all → GitHub Release with zips + registry.json
        └── pages.yml                 # deploy site to GitHub Pages (or Azure Static Web Apps, §10)
```

**Why there are two layouts:** people author and browse in `agents/<phase>/<agent>/` and `toolkits/<kit>/<skill>/`, which mirror the catalogue slide. Install tools such as `gh skill`, `npx skills` and Copilot's repo discovery expect a flat `skills/<name>/SKILL.md`. So `tools/flatten.py` copies every source folder into a flat `skills/` folder. That folder is committed so those tools work straight from GitHub, and CI fails if it drifts from the source. The spec requires `name` to equal the folder name. Phase and kit folders are only grouping, and every agent folder name is unique across the repo, which the validator checks.

**Why `ey-` prefix:** Codex does not merge two skills that share a name, so both copies show up in its selectors. A prefix prevents clashes with community skills such as a generic `code-review`. The prefix is set once in `catalog.yaml` (`prefix: ey-`).

## 4. Skill authoring conventions

### 4.1 Frontmatter (portable subset only)

```yaml
---
name: ey-code-review                       # == folder name; lowercase, digits, single hyphens; ≤ 64 chars
description: >-                            # ≤ 1024 chars; WHAT + WHEN + trigger words + NOT-for boundary
  Reviews code changes for defects, inconsistencies and coding-standard violations ...
license: Proprietary. See LICENSE in the source repository.
compatibility: Toolkit skills only, e.g. "Requires Python 3.10+; optional: git"
metadata:
  version: "1.0.0"
  catalog: "launchpad"                     # launchpad | toolkit
  phase: "03-review-optimization"          # launchpad only
  kit: ""                                  # toolkit only, e.g. "security-compliance"
  owner: "ey-sdlc-agents"
---
```

**Description rules** (these decide whether the agent triggers the skill):
- Start with an action verb in the third person ("Generates…", "Reviews…").
- Name concrete trigger phrases users will type ("review my PR", "write unit tests", "why is this test failing").
- Name file types, frameworks and domains covered.
- End with a "Not for: … (use ey-xyz)" boundary to stop near-duplicate skills colliding.
- Front-load the main use case, because some hosts shorten descriptions when many skills are installed.

### 4.2 Body structure (every SKILL.md uses these headings, in this order)

```
# <Agent display name>
One-sentence purpose.

## When to use
## When not to use            (point to the sibling skill)
## Before you start           (standard project-context block from shared/snippets, see §6)
## Workflow                   (numbered, imperative steps; decision tree where needed)
## Output                     (exact file path(s) + template from assets/)
## Human gate                 (only where the agent ends at a gate; exact approval wording)
## Guardrails                 (what the agent must never do)
## Works with                 (sibling skills + toolkit scripts it can call if installed)
```

Toolkit skills add `## Scripts` between Workflow and Output, with the exact command line for each script, the instruction "run with `--help` first; do not read the script source unless it fails", and how to read the JSON output.

### 4.3 Script invocation wording (cross-tool safe)

Use this wording exactly, because each tool installs the skill in a different place:

> Run `python3 scripts/<script>.py --help` **from this skill's base directory**, passing the target repository path with `--path`. On Windows use `py -3` if `python3` is not found.

### 4.4 Output locations (in the consuming project)

| Kind | Default path | Profile key |
|---|---|---|
| Human artefacts: stories, ADRs, designs, reviews, journey log | `docs/sdlc/<area>/` | `paths.docs` |
| Machine reports from toolkit scripts | `.ey-agents/reports/<skill>/<YYYYMMDD-HHMM>.{json,md,sarif}` | `paths.reports` |
| Journey state | `docs/sdlc/JOURNEY.md` | — |

### 4.5 Size and style limits (enforced by `tools/validate.py`)
- `SKILL.md` ≤ 300 lines (hard fail at 500, the spec's limit). Each reference file ≤ 400 lines.
- References are linked with relative paths, one level deep, and every linked file must exist.
- No secrets, internal URLs, client names or personal data.
- Placeholder content must carry the literal banner `REPLACE WITH HCL OFFICIAL`, and the site shows a "draft standards" badge while any skill still contains it.

## 5. `catalog.yaml` (display and grouping metadata)

```yaml
prefix: ey-
brand: { org_name: "EY", product: "SDLC Agent Launchpad", toolkits_name: "Agent Accelerator Toolkits" }
repo: { github: "<org>/ey-sdlc-agents", default_branch: main }
tools:                      # drives site picker, CLI targets, zip layouts
  - { id: claude-code,      label: "Claude Code",        icon: claude-code.svg }
  - { id: github-copilot,   label: "GitHub Copilot",     icon: github-copilot.svg }
  - { id: codex,            label: "OpenAI Codex",       icon: codex.svg }
  - { id: antigravity,      label: "Google Antigravity", icon: antigravity.svg }
  - { id: agentforce-vibes, label: "Agentforce Vibes",   icon: agentforce-vibes.svg }
phases:
  - { id: "00-orchestration",        title: "Orchestration",                outcome: "..." }
  - { id: "01-discovery-design",     title: "Discovery & Design",           outcome: "..." }
  - { id: "02-code-development",     title: "Code Development",             outcome: "Faster, consistent builds with reusable UI, APIs and standards-aligned code" }
  - { id: "03-review-optimization",  title: "Code Review & Optimization",   outcome: "Higher code quality requiring less rework, improved performance and maintainability" }
  - { id: "04-testing-security",     title: "Testing & Security",           outcome: "Faster, safer releases with earlier defect detection and reduced manual testing" }
  - { id: "05-release",              title: "Release",                      outcome: "..." }
kits: [ { id: code-quality, title: "Code Quality", icon: ... }, ... ]   # 6 kits, see 03 doc
skills:                     # card text + ordering; must match skills/ folders 1:1 (validator checks)
  - { name: ey-code-review, display: "Code Review Agent", card: "Flags defects, inconsistencies and standards violations", phase: 03-review-optimization, order: 1, icon: search }
bundles:
  - { id: sdlc-full-journey, title: "Full SDLC Journey", skills: [all launchpad] }
  - { id: salesforce-delivery-pack, title: "Salesforce Delivery Pack", skills: [ey-salesforce-deployment, ey-apex-static-scan, ey-sf-metadata-inventory, ey-sf-deploy-validate, ey-security-testing, ey-test-case-generation] }
  # + one bundle per phase and one per kit
```

## 6. Project-context layer (how agents adapt to HCL guidelines and the tech stack)

`ey-agents init` (or the first skill to run, if the file is missing) creates this in the **consuming** repository:

```
<consumer-repo>/
└── .ey-agents/
    ├── profile.yaml          # tech stack, standards, gates, paths (committed)
    ├── standards/            # optional project overrides, read AFTER the pack (committed)
    │   └── project-rules.md
    ├── secrets-allowlist.yaml# false-positive suppressions for ey-secrets-scan (committed)
    ├── lock.json             # installed skills, versions, sha256, tool targets (committed)
    └── reports/              # toolkit outputs (add to .gitignore by default)
```

`profile.yaml` fields:

```yaml
project: { name: "", domain: "" }
stack:
  languages: [java, typescript]          # drives pack selection, test frameworks, linters
  frameworks: [spring-boot, angular]
  datastores: [postgresql]
  platform: [azure]                      # or salesforce, aws, gcp
  salesforce: { api_version: "62.0", default_org_alias: "" }  # only when platform includes salesforce
standards:
  packs: [hcl-general, java-spring, javascript-typescript, security-owasp]
  overrides: .ey-agents/standards/project-rules.md
testing: { unit: junit5, frontend: jest, e2e: playwright, coverage_threshold: 80 }
gates:
  enabled: [story, design, code, release]
  approvers: []                           # names/roles, shown in gate prompts
paths: { src: src, tests: tests, docs: docs/sdlc, reports: .ey-agents/reports }
integrations: { issue_key_pattern: "[A-Z]+-\\d+" }
```

**Standard "Before you start" block** (from `shared/snippets/project-context.md`, inserted into every skill):
1. Read `.ey-agents/profile.yaml` if present. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` if installed, then `.ey-agents/standards/*.md`. Project rules win over packs, and packs win over general practice.
2. If the profile is missing: infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), state what was inferred, and suggest `npx github:<org>/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.

## 7. Distribution details

### 7.1 Target path map (`cli/src/targets.js`, also used for zip layouts)

| Tool id | Project dir | Global dir | Notes |
|---|---|---|---|
| `claude-code` | `.claude/skills` | `~/.claude/skills` | |
| `github-copilot` | `.github/skills` | `~/.copilot/skills` | Copilot also reads `.claude/skills` and `.agents/skills` (project), and `~/.agents/skills` (global). `~/.claude/skills` is read only by VS Code, not documented for Copilot CLI |
| `codex` | `.agents/skills` | `~/.agents/skills` | Docs moved to learn.chatgpt.com/docs/build-skills (paths unchanged) |
| `antigravity` | `.agents/skills` | `~/.gemini/config/skills` | Legacy `.agent/skills` is read but we don't write there. The Antigravity CLI also reads `~/.gemini/skills` and `~/.gemini/antigravity-cli/skills` |
| `agentforce-vibes` | `.vibes/skills` | — (v1: project only; warn if `--global`) | Global scope still has no documented path (rechecked 2026-12-09) |

_Verified against the official docs on 2026-12-09._

**Dedupe rule:** Copilot reads `.claude/skills` and `.agents/skills`, and Codex and Antigravity share `.agents/skills`. To avoid duplicate skills in selectors, the CLI computes the **minimum set of directories** for the chosen tools:
- `claude-code` + `github-copilot` → write `.claude/skills` only, and tell the user Copilot picks it up.
- `codex` + `antigravity` (+ `github-copilot`) → write `.agents/skills` once.
- Global scope dedupes only on documented shared reads: `github-copilot` + `codex` → `~/.agents/skills`. `claude-code` + `github-copilot` globally writes both folders.
- `--layout per-tool` disables dedupe for teams that want explicit folders.

### 7.2 CLI commands

```
npx github:<org>/ey-sdlc-agents <command>

  init                         create .ey-agents/profile.yaml interactively (or --yes with detected defaults);
                               offer marker-block pointer in AGENTS.md / CLAUDE.md / .github/copilot-instructions.md
  list [--catalog launchpad|toolkit] [--phase 03] [--kit security-compliance]
  add <skill...|bundle:<id>> --tool <ids> [--global] [--layout dedupe|per-tool] [--ref <tag>] [--yes]
  remove <skill...> [--tool <ids>]
  update [<skill...>]          compares lock.json sha256 with registry; shows diff summary; asks before overwrite
  doctor                       checks paths, duplicates, Python availability for toolkits, profile validity
  bundle <skill...> --tool <id> --out bundle.zip   (offline zip; same layout as site downloads)
```

Behaviour: interactive when run in a TTY with missing args, non-interactive with `--yes`. It never overwrites a locally modified skill without asking (sha mismatch against the lock), and it never edits files outside the target skill folders and `.ey-agents/` (marker blocks only after confirmation).

### 7.3 Zip layouts (site and `bundle` command)

The zip is rooted so that **unzipping at the repository root places files correctly**:

```
ey-sdlc-bundle-claude-code.zip
└── .claude/skills/ey-code-review/SKILL.md …
    + .ey-agents/profile.yaml   (template, only if not already present: README inside zip explains)
    + EY-AGENTS-README.txt      (what was included, how to invoke, how to update)
```

### 7.4 Claude Code plugin marketplace
- `.claude-plugin/marketplace.json` lists one plugin per bundle (`sdlc-full-journey`, the per-phase plugins, `salesforce-delivery-pack`, `toolkit-*`).
- Each `plugins/<id>/.claude-plugin/plugin.json` has name, version, description and author; member skills are copied under `plugins/<id>/skills/`.
- Generated by `tools/build_plugins.py`. CI runs `claude plugin validate .` when the Claude CLI is available, otherwise a JSON-schema check against `https://json.schemastore.org/claude-code-marketplace.json`.
- Plugin skills are namespaced by Claude Code (`/sdlc-review-optimization:ey-code-review`). Docs mention both invocation forms.

## 8. Build pipeline and validation

`npm run build` → `python3 tools/build_all.py`:

0. **flatten**: copy `agents/*/*/` and `toolkits/*/*/` into a flat `skills/<name>/` (removing stale folders). Runs after sync so vendored files are included.
1. **sync**: vendor `shared/python/*.py` into every toolkit's `scripts/`, the packs into `ey-coding-standards/references/packs/`, and the snippet into each SKILL.md between `<!-- ey:project-context:start -->` and `<!-- ey:project-context:end -->` markers.
2. **validate** (fails the build on any error):
   - Spec rules: name format, name equals folder, description 1–1024 chars, frontmatter is valid YAML.
   - House rules: required headings present and in order; `metadata.version` is semver; line limits; relative links resolve; `catalog.yaml` ↔ `agents/` + `toolkits/` match 1:1 (each skill sits in the phase or kit folder that catalog.yaml assigns it); agent folder names unique repo-wide; description has a "Not for" boundary; no duplicate descriptions (fuzzy similarity < 0.8); toolkit skills have `scripts/` and a `## Scripts` section; every script responds to `--help` with exit 0; secret patterns absent.
   - Uses `skills-ref validate` from agentskills when installed, as an extra check.
3. **registry**: `dist/registry.json` with `{schema_version, generated_at, repo, tools[], phases[], kits[], bundles[], skills[{name, display, description, card, catalog, phase|kit, version, files[], sha256, size, scripts[], requires}]}`.
4. **downloads**: zips per skill × tool, per bundle × tool, plus `ey-sdlc-all-<tool>.zip`.
5. **plugins**: Claude plugins and marketplace.
6. **site**: copies registry, zips and brand assets into `site/`, then runs `astro build`.

Actual run order: sync → flatten → validate → registry → downloads → plugins → site. CI drift check: run sync, flatten and plugins, then fail if `git status` shows changes to committed generated files (`skills/**`, `agents/**/_ey_*.py`, `toolkits/**/_ey_*.py`, `plugins/**`, `.claude-plugin/**`, marker blocks).

## 9. Testing and evals

| Layer | What | Tooling |
|---|---|---|
| Script unit tests | Every toolkit script: fixtures in `tests/skills/<name>/fixtures/`, golden JSON outputs, exit codes, Windows path handling | pytest, run on ubuntu, windows and macOS in CI |
| Skill trigger evals | `evals/<skill>.yaml`: ≥ 5 `should_trigger` and ≥ 5 `should_not_trigger` prompts (including sibling-skill confusables) | Run manually with Claude Code headless (`claude -p`) via `tools/run_evals.py`; report is a CI artifact (not gating in v1) |
| Behaviour evals | 2–3 scenario prompts per launchpad skill against a small sample repo (`tests/sample-repos/{java-spring,ts-react,salesforce-dx}`) with checklists | Manual or nightly; results in `evals/results/` |
| CLI integration | Install / remove / update / dedupe into temp git repos for all 5 targets, project and global (global uses a temp HOME) | `node --test` |
| Site | Build, link check, accessibility | `astro build`, `lychee` or a built-in link checker, Lighthouse CI |

## 10. Governance, security and hosting

- **Ownership:** `CODEOWNERS` gives one owner per phase or kit. Two approvals are needed for any change under `skills/*/scripts/`.
- **Versioning:** semver per skill in `metadata.version` (a breaking change to output paths or the profile schema is a major bump). Repo releases are tagged `vYYYY.MM.N` and carry per-skill versions in the registry.
- **Script safety policy** (`SECURITY.md`): scripts are read-only on source by default; only `--output` paths are written. No network unless the script documents it and supports `--offline` (only `ey-dependency-audit` calls OSV.dev). No telemetry. No shelling out to anything except git, sf and documented scanners. Secrets are always redacted in output. Bandit and ruff run in CI on all scripts.
- **No auto-approval:** no skill pre-approves tools (`allowed-tools` is unused), so each coding agent's normal permission prompts stay in force.
- **Hosting the site:** GitHub Pages works for a private repo on GitHub Enterprise Cloud with private Pages enabled. If "sign in to download" is required (as in the reference page), use **Azure Static Web Apps with Microsoft Entra ID** (EY SSO). The site is static either way, and only the hosting config changes. v1 ships with Pages; SSO is phase 2.
- **Deprecation:** set `metadata.deprecated: "use ey-xyz"`. The site hides the skill from the grid and shows a notice on its detail page, and `ey-agents update` warns.
