# Install for Google Antigravity

**Prerequisites:** Google Antigravity; Node 18+ for the CLI (or just unzip a download); Python 3.10+ for toolkit skills.

| Scope | Folder |
|---|---|
| Project (commit it to share with the team) | `.agents/skills/` |
| Global (every project on this machine) | `~/.gemini/config/skills/` |

## Install
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents init                       # once per repository
npx github:ayushmancolab1-ux/ey-sdlc-agents add ey-code-review --tool antigravity
npx github:ayushmancolab1-ux/ey-sdlc-agents add bundle:sdlc-full-journey --tool antigravity
```
Add `--global` to install into `~/.gemini/config/skills/`.

Manual: download a zip from the catalogue site with **Google Antigravity** selected and unzip it at the repository root. It creates `.agents/skills/<skill>/`.

## Verify
Open the Customizations panel. Skills load from the folder and trigger on their description.

## Update and remove
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents update
npx github:ayushmancolab1-ux/ey-sdlc-agents remove ey-code-review
npx github:ayushmancolab1-ux/ey-sdlc-agents doctor   # duplicates, missing files, Python
```
The CLI never overwrites a skill you edited locally without asking (`.ey-agents/lock.json` keeps a sha256 per install).
