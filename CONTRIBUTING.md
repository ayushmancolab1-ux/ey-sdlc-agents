# Contributing

Thanks for improving the EY SDLC agents. Read [docs/authoring-guide.md](docs/authoring-guide.md) first; `planning/` is the specification and wins over everything else.

## Set up
```bash
uv venv --python 3.12 .venv && uv pip install --python .venv -r pyproject.toml --extra dev
npm ci
```

## Change, check, commit
1. Edit sources only: `agents/`, `toolkits/`, `catalog.yaml`, `shared/`, `evals/`, `tools/`, `cli/`, `catalogue_frontend/`. Never hand-edit `skills/`, `plugins/`, `.claude-plugin/`, `cli/catalog.json` or vendored `scripts/_ey_*.py`.
2. Run `npm run build` (sync, flatten, validate, registry, zips, plugins, site) and `npm test`. Commit the regenerated files with your change; CI's drift check fails otherwise.
3. Use conventional commits: `feat(agents): …`, `feat(toolkits): …`, `fix(cli): …`, `docs: …`, `ci: …`.
4. Open a pull request with the template filled in. Script changes need two approvals (see [governance](docs/governance.md)).

## Rules that CI enforces
- Skill frontmatter, heading order, line limits, links, evals (≥ 5/5) and description similarity (`tools/validate.py --strict`).
- Ruff, Bandit, pytest with ≥ 85% coverage on Linux, macOS and Windows with Python 3.10 and 3.12.
- CLI and site unit tests with Node 18 and 22.
- Generated files are current; the Claude plugin marketplace validates; site links resolve.

## Never commit
Secrets or tokens (including `.ghenv`), client names, personal data, or real credentials in fixtures. Build secret-like test data from fragments at runtime. Don't add vendor or EY artwork other than the official files in `planning/reference/brand/`.
