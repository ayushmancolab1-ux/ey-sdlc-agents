## What and why
<!-- One or two sentences. Link the issue. -->

## Type
- [ ] New skill
- [ ] Skill change (bumped `metadata.version`)
- [ ] Toolkit script change (needs two approvals)
- [ ] CLI / site / build / CI
- [ ] Docs only

## Checklist
- [ ] `npm run build` and `npm test` pass locally, and regenerated files are committed
- [ ] Evals updated (≥ 5 should-trigger, ≥ 5 should-not-trigger, including sibling skills)
- [ ] Description still ends with a "Not for … (use ey-x)" boundary
- [ ] Scripts: positive and negative test per rule, `--help` works, no network or source writes
- [ ] No secrets, client names or personal data
