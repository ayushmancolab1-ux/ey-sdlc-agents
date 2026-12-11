# Docs quality checklist

Every "no" is fixed or listed in your summary.

## Accurate
- [ ] Every command was taken from the build files and either ran here or is marked not verified.
- [ ] Runtime and tool versions match the manifests.
- [ ] Every configuration setting listed exists in the code or `.env.example`, and none in the code is missing.
- [ ] Every relative link and file path resolves.
- [ ] API reference is generated from, or checked against, the current schema.

## Useful
- [ ] The first screen tells a new reader what this is and how to run it.
- [ ] Procedures are numbered steps with one action each.
- [ ] Examples are complete enough to copy and run.
- [ ] Known pitfalls and their fixes are written down where a reader will meet them.

## Maintainable
- [ ] One source of truth per fact; other pages link to it.
- [ ] Docs live next to the code they describe and are linked from the README or docs navigation.
- [ ] No dates, version numbers or counts that will silently go stale unless generated.
- [ ] Open questions are marked `TODO:` with an owner role, not left as guesses.

## Safe and inclusive
- [ ] No secrets, internal hostnames, customer names or personal data; examples use `example.com` and placeholders.
- [ ] Plain language, short sentences, defined acronyms.
- [ ] Images have alt text; diagrams have a text description or are in a text format (Mermaid, PlantUML).
- [ ] Headings form a logical outline (one H1, no skipped levels).
