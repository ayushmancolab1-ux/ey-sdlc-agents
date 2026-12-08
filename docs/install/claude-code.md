# Install for Claude Code

**Prerequisites:** Claude Code; Node 18+ for the CLI (or just unzip a download); Python 3.10+ for toolkit skills.

| Scope | Folder |
|---|---|
| Project (commit it to share with the team) | `.claude/skills/` |
| Global (every project on this machine) | `~/.claude/skills/` |

## Install
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents init                       # once per repository
npx github:ayushmancolab1-ux/ey-sdlc-agents add ey-code-review --tool claude-code
npx github:ayushmancolab1-ux/ey-sdlc-agents add bundle:sdlc-full-journey --tool claude-code
```
Add `--global` to install into `~/.claude/skills/`.

Manual: download a zip from the catalogue site with **Claude Code** selected and unzip it at the repository root. It creates `.claude/skills/<skill>/`.

## Verify
Run `/skills` in Claude Code; the `ey-` skills are listed. Invoke one with `/ey-code-review` or ask naturally.

## Update and remove
```bash
npx github:ayushmancolab1-ux/ey-sdlc-agents update
npx github:ayushmancolab1-ux/ey-sdlc-agents remove ey-code-review
npx github:ayushmancolab1-ux/ey-sdlc-agents doctor   # duplicates, missing files, Python
```
The CLI never overwrites a skill you edited locally without asking (`.ey-agents/lock.json` keeps a sha256 per install).
