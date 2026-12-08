EY SDLC Agent Launchpad: skill bundle for {{tool_label}}
=========================================================

Unzip this file at the ROOT of your repository. It contains:

  {{dir}}/<skill>/       one folder per skill (SKILL.md + references/assets/scripts)
  .ey-agents/profile.template.yaml
                         project profile template. If you do not already have
                         .ey-agents/profile.yaml, rename this file to profile.yaml and fill it in.
                         (It is shipped as a template so unzipping never overwrites your profile.)

Skills included ({{count}}):
{{skills}}

How to use
  {{invoke_help}}
  Toolkit skills (scripts/ folder) need Python 3.10+ on PATH (python3, or py -3 on Windows).

How to update or remove
  npx github:{{repo}} update            # compares with .ey-agents/lock.json, asks before overwriting
  npx github:{{repo}} remove <skill> --tool {{tool_id}}
  Or download a fresh bundle from the Launchpad site and unzip it again.

Internal use only. See LICENSE in the source repository.
