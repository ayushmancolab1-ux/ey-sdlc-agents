# Runbook: <AlertName>

| Field | Value |
|---|---|
| Service | <service> |
| Alert | <AlertName> (<severity>) |
| Alert source | <file path or monitor ID> |
| Owner | <team / rotation> |
| Last reviewed | <YYYY-MM-DD> |
| Last used in an incident | <date / incident link, or never> |

## What this alert means
<The condition in plain words, and what users experience when it fires.>

Fires when: `<alert expression or condition>`

## Likely causes
1. <Most common cause>: <how to recognise it>
2. …

## Preconditions
- Access: <role / group>, requested via <process>.
- Tools: <CLI, version>, <console>.
- Dashboards: <link>. Logs: <link or query>.

## Diagnostics (read-only)
1. **<Check name>**
   ```sh
   <command>
   ```
   Normal: <what you expect>. Abnormal: <what indicates a problem> -> go to Action <n>.
2. …

## Actions (safest first)
### Action 1: <name>
- Risk: low / medium / high. Reversible: yes / no.
- Approval: none / incident commander / <role>.
- Steps:
  ```sh
  <command>
  ```
- Takes effect in: <time>. Verify: <metric or check>.
- Undo: <steps>.

### Action 2: <name>
> **Warning:** <what this destroys or changes irreversibly>. Get approval from <role> before running.
- …

## Verification
<Which metrics must return to normal, and for how long, before the alert is considered resolved.>

## Escalation
| Condition | Escalate to | Hand over |
|---|---|---|
| No improvement after <n> min | <rotation> | Timeline, checks run, actions taken |
| Data integrity or security concern | <rotation> | … |

## Related
- Service overview: <link>
- Other runbooks: <links>
- Past incidents: <links>
