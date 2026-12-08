# Severity and confidence guide

| Severity | Use when | Gate effect |
|---|---|---|
| **Blocker** | Wrong behaviour for an acceptance criterion; data loss or corruption; an exploitable security issue; build or test broken; secret committed | Request changes |
| **Major** | A probable defect in an edge case; new logic with no tests; an error swallowed; a clear performance regression; an authorisation check missing on an internal path | Request changes unless an agreed follow-up exists |
| **Minor** | Maintainability, naming, small duplication, a missing log context, a standards rule at "warn" level | Approve with comments |
| **Info** | Suggestions, alternatives, praise for good patterns | None |

**Confidence:**
- **High:** you traced the path and can describe the failing input.
- **Medium:** likely, but it depends on context you couldn't confirm.
- **Low:** worth a look, and possibly intended.

**Calibration rules:**
- Style-only findings are never above Minor.
- When unsure between two severities, choose the lower one and say why in the finding.
- One root cause equals one finding, even if it appears in several places. List the locations.
