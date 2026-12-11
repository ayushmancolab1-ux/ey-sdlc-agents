# Runbook quality checklist

A runbook passes when an on-call engineer new to the service can follow it without asking anyone. Fix every "no" before publishing, or mark the step "to verify".

## Scope
- [ ] One alert (or one operational task) per runbook.
- [ ] The alert name and source match the alert definition exactly.
- [ ] The alert definition links back to this runbook.

## Clarity
- [ ] The first section says what users experience, not only the metric.
- [ ] Every step is a numbered, single action with an exact command, query or console path.
- [ ] Placeholders are marked (`<namespace>`, `<region>`) and explained once.
- [ ] No vague verbs: "check", "look at", "restart if needed" are replaced by what to run and what result to expect.
- [ ] Expected normal and abnormal output is stated for each diagnostic.

## Safety
- [ ] Diagnostics are read-only and come before any action.
- [ ] Actions are ordered from least to most risky.
- [ ] Each action states risk, reversibility, approver and undo steps.
- [ ] Destructive actions carry a warning line and require approval.
- [ ] No secrets, tokens, passwords or connection strings; only where to obtain them.

## Completeness
- [ ] Access and tools needed are listed with how to get them.
- [ ] Verification says which signal must recover and for how long.
- [ ] Escalation has time-based and condition-based triggers and names rotations, not people.
- [ ] Links to dashboards, logs and related runbooks resolve.

## Maintenance
- [ ] Owner and last-reviewed date are filled in.
- [ ] Review due after every incident that used it, and at least every six months.
