# Install for OpenAI Codex

**Prerequisites:** OpenAI Codex; Node 18+ for the CLI (or just unzip a download); Python 3.10+ for toolkit skills.

| Scope | Folder |
|---|---|
| Project (commit it to share with the team) | `.agents/skills/` |
| Global (every project on this machine) | `~/.agents/skills/` |

## Install
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents init                       # once per repository
npx github:ayushmancolab1-ux/ey-sdlc-agents add ey-code-review --tool codex
npx github:ayushmancolab1-ux/ey-sdlc-agents add bundle:sdlc-full-journey --tool codex
```
Add `--global` to install into `~/.agents/skills/`.

Manual: download a zip from the catalogue site with **OpenAI Codex** selected and unzip it at the repository root. It creates `.agents/skills/<skill>/`.

## Verify
Run `/skills` in Codex, or type `$` to list skills. Invoke with `$ey-code-review`.

## Update and remove
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents update
npx github:ayushmancolab1-ux/ey-sdlc-agents remove ey-code-review
npx github:ayushmancolab1-ux/ey-sdlc-agents doctor   # duplicates, missing files, Python
```
The CLI never overwrites a skill you edited locally without asking (`.ey-agents/lock.json` keeps a sha256 per install).
