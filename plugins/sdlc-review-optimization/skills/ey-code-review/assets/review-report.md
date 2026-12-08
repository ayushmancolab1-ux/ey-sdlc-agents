# Code review: <branch or PR title>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Scope | `git diff <base>...HEAD`: N files, +A/−D lines |
| Intent | <story ID / PR summary> |
| Standards packs | <packs loaded, or "none (inferred conventions)"> |
| Scanners run | <ey-code-health-scan, ey-secrets-scan, … or "none installed"> |
| **Verdict** | **Approve / Approve with comments / Request changes** |

## Summary
<2–4 sentences: overall quality, main risks, what must change before merge.>

| Blocker | Major | Minor | Info |
|---|---|---|---|
| 0 | 0 | 0 | 0 |

## Findings

### [B1] <short title>
- **Severity / confidence:** Blocker / high
- **Location:** `path/to/file.ext:42`
- **Problem:** <what is wrong>
- **Why it matters:** <impact>
- **Suggested fix:**
  ```
  <snippet>
  ```
- **Rule:** <HCL-XXX-NNN or checklist item>

<!-- repeat per finding: B#, M#, m#, I# -->

## Tests reviewed
<new or changed tests, gaps found>

## Gate note (Gate 3, Code)
<what the approver should know: verdict, open items, agreed follow-ups>
