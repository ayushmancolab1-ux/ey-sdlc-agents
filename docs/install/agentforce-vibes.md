# Install for Agentforce Vibes

**Prerequisites:** Agentforce Vibes; Node 18+ for the CLI (or just unzip a download); Python 3.10+ for toolkit skills.

| Scope | Folder |
|---|---|
| Project (commit it to share with the team) | `.vibes/skills/` |
| Global (every project on this machine) | not supported in v1 |

## Install
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents init                       # once per repository
npx github:ayushmancolab1-ux/ey-sdlc-agents add ey-code-review --tool agentforce-vibes
npx github:ayushmancolab1-ux/ey-sdlc-agents add bundle:sdlc-full-journey --tool agentforce-vibes   # project scope only
```

Manual: download a zip from the catalogue site with **Agentforce Vibes** selected and unzip it at the repository root. It creates `.vibes/skills/<skill>/`.

## Verify
Open the Skills panel in Agentforce Vibes (VS Code or Code Builder). Skills trigger on their description.

## Update and remove
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents update
npx github:ayushmancolab1-ux/ey-sdlc-agents remove ey-code-review
npx github:ayushmancolab1-ux/ey-sdlc-agents doctor   # duplicates, missing files, Python
```
The CLI never overwrites a skill you edited locally without asking (`.ey-agents/lock.json` keeps a sha256 per install).
