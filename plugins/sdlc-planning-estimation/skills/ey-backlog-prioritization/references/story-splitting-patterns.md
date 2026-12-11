# Story splitting patterns

Split so that every slice still delivers something a user or stakeholder can see and test. Never split by technical layer ("backend story", "UI story", "database story"); those slices deliver nothing on their own.

Try the patterns roughly in this order and stop at the first that gives slices of one sprint or less.

| # | Pattern | Split by | Example |
|---|---|---|---|
| 1 | Workflow steps | Each step of a multi-step process | "Apply for credit" → submit application / upload documents / see decision |
| 2 | Business rule variations | One rule per slice | Discounts → flat discount / percentage / tiered by customer |
| 3 | Happy path first | Main success path now, exceptions later | Payment → card succeeds / card declined / 3-D Secure challenge |
| 4 | Data variations | Type or source of data | Import → CSV / Excel / API feed |
| 5 | Interface variations | Channel or device | Self-service → web / mobile / call-centre screen |
| 6 | Operations (CRUD) | Create, read, update, delete | Manage addresses → add / view / edit / remove |
| 7 | Simple then complex | Minimal version, then enhancements | Search → by exact ID / by name / fuzzy with filters |
| 8 | Defer performance | Make it work, then make it fast | Report → correct results / under 2 s for 1M rows |
| 9 | Roles | Actor | Approve → team lead / finance / auditor read-only |
| 10 | Spike | Unknown blocks sizing | Time-boxed investigation, then the real story |

## Checks for each slice
- [ ] Delivers a visible, testable outcome on its own.
- [ ] Has its own acceptance criteria (ask ey-requirements-analyst to write them if the parent's don't divide cleanly).
- [ ] Fits in one sprint for the team.
- [ ] Keeps the parent ID with a suffix (`STORY-12a`) so traceability holds.
- [ ] The slices together cover the parent's acceptance criteria; nothing fell out.
- [ ] A spike has a time box and a named question it answers.
