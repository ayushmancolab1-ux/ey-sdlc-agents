# Architecture

```
agents/<phase>/<skill>/      toolkits/<kit>/<skill>/      catalog.yaml      shared/
          │                            │                        │                │
          └──────────── tools/sync.py (vendors shared/ helpers, packs, context block) ◄┘
                                       │
                         tools/flatten.py → skills/<name>/            (generated, committed)
                                       │
                tools/validate.py --strict (spec + house rules, evals, similarity, secrets)
                                       │
       tools/build_registry.py → cli/catalog.json (committed) + dist/registry.json
                                       │
       tools/build_downloads.py → dist/downloads/{skill,bundle}/<tool>/*.zip, ey-sdlc-all-<tool>.zip
                                       │
       tools/build_plugins.py → plugins/<bundle>/ + .claude-plugin/marketplace.json (committed)
                                       │
       catalogue_frontend/ (Astro) → catalogue_frontend/dist/  (GitHub Pages)
```

`npm run build` runs the whole chain (`tools/build_all.py`). `tools/check_drift.py` fails CI when the committed generated files are stale.

## Components
| Part | Tech | Notes |
|---|---|---|
| Skills | Agent Skills `SKILL.md` | Portable frontmatter only (`name`, `description`, `license`, `metadata`, `compatibility`). |
| Toolkit scripts | Python 3.10+, standard library | Shared `_ey_common.py` (flags, JSON envelope, SARIF, exit codes, safe subprocess/XML/paths) and `_ey_parsers.py` (manifest and lockfile parsers) are vendored into each skill so a skill folder works on its own. |
| Build tools | Python, standard library | One YAML-subset parser in `shared/python/_ey_common.py`; PyYAML is used when present. |
| CLI `ey-agents` | Node 18+ ESM, no dependencies | Reads `cli/catalog.json` (tool path map, bundles, sha256 per skill). Installs from its own package copy or a `--ref` sparse clone. |
| Site (`catalogue_frontend/`) | Astro static, one tiny script (copy buttons) | Reads `dist/registry.json`. Each agent card has one circle per coding agent; each opens `/agents/<skill>/<tool>/` with the prebuilt zip, the CLI command and a ready-to-paste instruction for that coding agent. |
| Claude plugins | `.claude-plugin/marketplace.json` | One plugin per bundle, each with copied skills (a root-sourced plugin would also scan `agents/` as subagents). |

## Tool folders and dedupe
The tool map lives in `catalog.yaml` (`tools[].project/global/reads_*`) and is shared by the CLI, the zip builder and the site. The CLI writes the smallest set of folders that covers every selected tool: Claude Code + Copilot → `.claude/skills`; Codex + Antigravity (+ Copilot) → `.agents/skills`; globally Copilot + Codex → `~/.agents/skills`. `--layout per-tool` writes each tool's own folder.

## Trust boundaries
- Toolkit scripts are read-only on source and offline (except `ey-dependency-audit`, which has `--offline`). Report writes derived from a scanned repo (`paths.*` in its profile, fixed file names) are confined to the repository and refuse symlinks that point out (`inside_repo`).
- The CLI treats a repository's `.ey-agents/lock.json` as untrusted: only catalogue skills folders and plain skill names are honoured, and project-scope writes refuse symlinked folders.
- XML is parsed with `safe_xml_fromstring` (no DTD entities). Subprocesses use `shell=False` with timeouts.
- Usage reporting (opt-in by signing in): the site's `api/` functions on Vercel with Neon Postgres store download, install and invoke events; the CLI's `login` links a laptop with a device code, and `~/.ey-agents/report.mjs` sends events from coding-assistant hooks or the agents' own step. Details: [usage-reporting.md](usage-reporting.md).
