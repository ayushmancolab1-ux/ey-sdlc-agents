# Security policy

## Reporting a vulnerability
Report suspected vulnerabilities privately through GitHub's **Report a vulnerability** (Security → Advisories) on this repository, or to the maintainers listed in `.github/CODEOWNERS`. Don't open a public issue. Include the affected skill, script or CLI command, a reproduction and the impact. We aim to acknowledge within 3 working days.

## Scope
- Toolkit scripts (`toolkits/**/scripts/`, `shared/python/`): code execution, path traversal, unsafe parsing, data leaving the machine.
- The `ey-agents` CLI: writes or deletes outside skill folders, lock-file or symlink abuse.
- Skill instructions that could lead a coding agent to leak secrets, skip a human gate or deploy without approval.
- The catalogue site and its API (`api/`): script injection, third-party requests, sign-in, session and access-control flaws.

## Design guarantees
- Toolkit scripts are read-only on source and make no network calls, except `ey-dependency-audit`, which queries OSV.dev with package names and versions only and supports `--offline`.
- Secret findings are redacted to 4 characters; scripts never print full credentials.
- Subprocesses run with `shell=False` and timeouts; XML is parsed without DTD entities; writes derived from a scanned repository stay inside it.
- The CLI treats a repository's lock file as untrusted, refuses symlinked project skill folders and never overwrites local edits without confirmation.
- Usage reporting is limited to signed-in downloads, installs and agent use (person, project, agent, version, coding assistant, time); never code, prompts or file contents. See [docs/usage-reporting.md](docs/usage-reporting.md). Toolkit scripts make no network calls.

## Supported versions
The latest release tag (`vYYYY.MM.N`) receives fixes.
