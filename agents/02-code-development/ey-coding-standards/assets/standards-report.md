# Coding standards report: <scope>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Mode | check / fix |
| Scope | <files, folder, or `git diff --name-only <base>...HEAD`>: N files |
| Standards packs | <hcl-general, security-owasp, …> (<"industry defaults: REPLACE WITH HCL OFFICIAL" if any pack still carries the banner>) |
| Project rules | <`.ey-agents/standards/project-rules.md`: overrides applied, or "none"> |
| Tools run | <prettier, eslint, ruff, dotnet format, spotless, checkstyle, PMD, ey-code-health-scan, … or "none configured (reviewed by reading)"> |
| **Verdict** | **Compliant / Compliant with warnings / Non-compliant** |

## Summary
<2–4 sentences: overall compliance, the rules broken most often, what must change before merge, what is already done well.>

| error | warn | info | Safe fixes available | Manual items |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 |

### By rule
| Rule | Title | Severity | Occurrences | Files | Fix |
|---|---|---|---|---|---|
| HCL-XXX-NNN | <rule title from the pack> | error | 0 | 0 | safe / manual |

## Violations

### HCL-XXX-NNN: <rule title>
- **Severity / category:** error / naming
- **Fix:** safe / manual
- **Locations:** `path/to/File.ext:42`, `path/to/File.ext:88` (and N more)
- **What's wrong:** <one line, quoting at most one line of the offending code>
- **Suggested fix:**
  ```
  <snippet in the pack's Good style>
  ```
- **Evidence:** <tool rule name, or "reviewed by reading">

<!-- repeat per rule, ordered error → warn → info, then by occurrence count -->

## Advisory (no rule ID)
<observations no loaded rule covers; candidates for a project rule. Functional defects go to ey-code-review.>

## Fixes applied (fix mode only)
| Rule | Files changed | Change | Command or method |
|---|---|---|---|
| HCL-XXX-NNN | 0 | <e.g. removed unused imports> | <e.g. `ruff check --fix src/orders`> |

- Confirmed by: <user message summary and time>
- Build and tests after fixes: <command and result, or "no command known">
- Reverted: <safe fixes that broke the build or tests, with the reason, or "none">

## Manual items left
| Rule | Location | Why it isn't mechanical | Suggested owner skill |
|---|---|---|---|
| HCL-XXX-NNN | `path:line` | <e.g. renames a public method used by other modules> | <ey-code-optimization / developer> |

## Notes
<suppressions without a reason, unknown override IDs, skipped paths, tools not installed and what installing them would add.>
