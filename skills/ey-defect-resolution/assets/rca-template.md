# RCA <defect ID>: <short title>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Defect / issue | <DEF-123 or issue key, link> |
| Reported as | <failing test / bug report / production error / deployment failure> |
| Severity | <Critical / High / Medium / Low, with one-line impact> |
| Environment | <local / CI / sandbox `alias` / version x.y.z> |
| Introduced by | <commit `abc1234` / PR / "pre-existing", or "unknown"> |
| Status | <Fixed / Contained (follow-up open) / Not reproduced> |

## Symptom
<What was observed, in the user's terms. Quote the key error line (secrets and personal data redacted).>

```
<error message and first project stack frame>
```

## Reproduction
- **Command or test:** `<exact command>`
- **Inputs / preconditions:** <data, user, configuration>
- **Rate:** <always / N of M runs>

## Investigation

| # | Hypothesis | Check | Result |
|---|---|---|---|
| H1 | <…> | <…> | Rejected: <evidence> |
| H2 | <…> | <…> | **Confirmed:** <evidence> |

## Root cause
<The wrong decision or missing case in the code, data or configuration, with `file:line`. One paragraph. Distinguish it from the symptom.>

**Other places with the same pattern:** <list with `file:line`, fixed here or "none found">

## Fix
- **Change:** <what changed and why this is the minimal correct fix>
- **Files:** `path/to/file.ext` (+A/−D)
- **Contract impact:** <none / callers affected>

```diff
<the key lines of the diff>
```

## Regression test
- **Test:** `<TestClass.method or file › name>`, tagged `<defect ID>`
- **Fails before fix:** yes, <message>
- **Passes after fix:** yes

## Verification

| Tests run | Command | Result |
|---|---|---|
| Regression test | `<cmd>` | Pass |
| Related tests | `<cmd>` | N passed, 0 failed |
| Full suite (if shared code changed) | via ey-test-execution, `docs/sdlc/test-runs/<date>.md` | <result> |

## Prevention
- <Test gap closed, check added (lint rule, static scan, contract test), acceptance criterion to add, monitoring or alert.>
- <Follow-ups for ey-code-optimization or the backlog, with owners if known.>
