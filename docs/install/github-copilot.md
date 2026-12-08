# Install for GitHub Copilot

**Prerequisites:** GitHub Copilot; Node 18+ for the CLI (or just unzip a download); Python 3.10+ for toolkit skills.

| Scope | Folder |
|---|---|
| Project (commit it to share with the team) | `.github/skills/` |
| Global (every project on this machine) | `~/.copilot/skills/` |
| Also reads | `.claude/skills/`, `.agents/skills/`, `~/.agents/skills/` |

## Install
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents init                       # once per repository
npx github:ayushmancolab1-ux/ey-sdlc-agents add ey-code-review --tool github-copilot
npx github:ayushmancolab1-ux/ey-sdlc-agents add bundle:sdlc-full-journey --tool github-copilot
```
Add `--global` to install into `~/.copilot/skills/`.

Manual: download a zip from the catalogue site with **GitHub Copilot** selected and unzip it at the repository root. It creates `.github/skills/<skill>/`.

## Verify
Run `/skills` in Copilot CLI, or check the skills list in VS Code Copilot Chat. Invoke with `/ey-code-review` or ask naturally.

## Update and remove
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents update
npx github:ayushmancolab1-ux/ey-sdlc-agents remove ey-code-review
npx github:ayushmancolab1-ux/ey-sdlc-agents doctor   # duplicates, missing files, Python
```
The CLI never overwrites a skill you edited locally without asking (`.ey-agents/lock.json` keeps a sha256 per install).
