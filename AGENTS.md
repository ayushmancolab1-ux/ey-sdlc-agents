# AGENTS.md

Conventions for any coding agent working in this repository are in [CLAUDE.md](CLAUDE.md). Read it first.

In short:
- Edit sources only: `agents/`, `toolkits/`, `shared/`, `catalog.yaml` and `evals/`.
- Never hand-edit the generated `skills/`, `plugins/` or `.claude-plugin/` folders.
- Run `npm run build` and `npm test` before committing.
