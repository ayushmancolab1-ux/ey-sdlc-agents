# Authoring guide

## Add a skill
1. Create the source folder: `agents/<phase>/ey-<name>/` (instruction skill) or `toolkits/<kit>/ey-<name>/` (script skill). Start from `shared/templates/skill-template/SKILL.md`.
2. Add a `skills:` entry to `catalog.yaml` (`name`, `display`, `phase` or `kit`, `order`, Lucide `icon`, one-line `card`). Add it to any bundles.
3. Write `evals/ey-<name>.yaml`: at least 5 `should_trigger` and 5 `should_not_trigger` prompts, including prompts meant for sibling skills (mark them `# ey-sibling`).
4. Run `npm run build` and commit the source **and** the regenerated `skills/`, `plugins/`, `.claude-plugin/` and `cli/catalog.json`.

## SKILL.md rules (checked by `tools/validate.py --strict`)
- Frontmatter keys: `name` (equals the folder), `description`, `license`, `metadata` (`version` semver, `catalog`, `phase` or `kit`, `owner`), and `compatibility` for toolkits. No tool-specific keys.
- `description` ≤ 1024 characters: third-person verb, trigger phrases, file types and frameworks, and a closing "Not for … (use ey-x)". It must be < 0.8 similar to every other description.
- Headings in order: `# Display name`, `## When to use`, `## When not to use`, `## Before you start`, `## Workflow`, `## Scripts` (toolkits only), `## Output`, `## Human gate` (optional), `## Guardrails`, `## Works with`.
- `SKILL.md` ≤ 300 lines; each reference ≤ 400 lines; relative links must resolve.
- Leave the `<!-- ey:project-context:start/end -->` block to `tools/sync.py`.

## Toolkit scripts
- Python 3.10+, standard library only; optional extras detected at runtime and declared in a PEP 723 header.
- Build the parser with `ey.build_parser(...)` to get the common flags (`--path --format --output --save --fail-on --profile --include --exclude --quiet --version`), and finish with `ey.emit(...)` for the JSON envelope, Markdown and SARIF.
- Exit codes: 0 ok, 1 findings at or above `--fail-on`, 2 usage error, 3 missing dependency.
- Read-only on source, no network (only `ey-dependency-audit`, with `--offline`), `shell=False` subprocesses with timeouts, `ey.inside_repo` for any path that comes from the scanned repo.
- Tests in `tests/skills/<name>/`: a positive and a negative case per rule, `--help`, exit codes, a golden `golden/sample.json` (shown on the site), and ≥ 85% coverage. Build secret-like fixtures from fragments at runtime; never commit them.
- Edit shared helpers only in `shared/python/`; `tools/sync.py` vendors them.

## Standards packs
Packs live in `shared/standards-packs/` and are synced into `ey-coding-standards`. Each rule has an ID (`HCL-JAVA-012`), rationale, bad and good examples and a severity. Packs still marked `REPLACE WITH HCL OFFICIAL` are industry defaults: replace them with the official HCL guidelines and remove the banner.
