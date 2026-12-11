---
name: ey-coding-standards
description: >-
  Applies and checks EY coding conventions, project templates and reusable components on existing or
  new code: naming, structure, comments and documentation, error handling, logging, formatting and
  banned patterns, using the standards packs selected in the project profile. Use when the user asks
  to apply coding standards, make code compliant with EY guidelines, check conventions, or generate
  code from an approved template. Not for finding functional defects (use ey-code-review).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "02-code-development"
  owner: "ey-sdlc-agents"
---

# Coding Standards Agent
Checks code against the EY standards packs and applies the safe, mechanical fixes, so every change follows the same conventions before review.

## When to use
- "Check this against EY standards", "are we following the coding conventions?", "make this module compliant".
- "Fix the formatting and naming issues in `src/orders/`" or "apply the coding standards to my branch".
- New code needs to start from an approved project template or reusable component.
- Another skill (code generation, code review) needs the rule IDs for a standards finding.

## When not to use
- Finding bugs, logic errors or missing tests: use **ey-code-review**.
- Restructuring code, removing duplication or reducing complexity: use **ey-code-optimization**.
- Writing a new feature from a story: use **ey-code-generation**, **ey-ui-development** or **ey-api-development** (they load these packs themselves).
- A full security assessment: use **ey-security-testing**. This skill checks the secure-coding rules in `security-owasp` only.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Decide the mode. **check** (the default) is read-only and writes a violations report. **fix** applies safe mechanical fixes after the user confirms, and lists the rest. If the user's wording is ambiguous ("look at the standards"), use check.
- Read [how to apply the packs](references/how-to-apply-packs.md): pack selection, precedence, suppressions, linter mappings and the safe-fix list.

## Workflow
1. **Select the packs.** Use `standards.packs` from the profile. Without a profile, always load `ey-general` and `security-owasp`, then add language packs from the manifests (see the selection table in the reference). The packs are:
   - [ey-general](references/packs/ey-general.md): naming, structure, docs, errors, logging and tests for every language.
   - [java-spring](references/packs/java-spring.md): Java 21 and Spring Boot 3.
   - [dotnet](references/packs/dotnet.md): .NET 8 and C# 12.
   - [javascript-typescript](references/packs/javascript-typescript.md): TypeScript 5, ESLint flat config, React.
   - [python](references/packs/python.md): Python 3.12 and ruff.
   - [salesforce-apex-lwc](references/packs/salesforce-apex-lwc.md): Apex, triggers and Lightning Web Components.
   - [security-owasp](references/packs/security-owasp.md): OWASP Top 10 2021 and ASVS 4.0.3.

   Then read `.ey-agents/standards/*.md`. Project overrides can turn rules off, change severity or add `PRJ-` rules, and they win over the packs. If a pack still carries the `REPLACE WITH EY OFFICIAL` banner, say in the report that it holds industry defaults.
2. **Fix the scope.** Use the files, folder or PR the user named. Otherwise use the branch's changed files (`git diff --name-only <base>...HEAD` plus uncommitted changes). Check the whole repository only when asked, and on a large repository propose a folder at a time. Skip generated and vendored paths (the reference lists them). Say what you're checking: packs, file count, mode.
3. **Run the project's own tools first.** If a formatter or linter is configured (Prettier, ESLint, ruff, `dotnet format`, Spotless, Checkstyle, PMD), run it in check mode and map its output to rule IDs with the reference's mapping table. Tool output is evidence; it beats reading by eye for formatting and naming.
4. **Review each file against the rules for its language**, plus `ey-general` and `security-owasp`. Read the rule's Bad and Good examples before you flag something, so you apply the rule's intent rather than its title. Honour inline suppressions that give a reason.
5. **Record each violation** with rule ID, severity (error, warn, info), `file:line`, a one-line description of what's wrong, and whether the fix is **safe** or **manual** (the pack's Fix column). When one rule is broken many times in a file, record it once with a count and the first locations. If something looks wrong but no rule covers it, list it as *advisory* without an ID; never invent rule IDs.
6. **Check mode:** write the report from [the template](assets/standards-report.md) and give the verdict: **Compliant** (no error or warn), **Compliant with warnings** (no error), or **Non-compliant** (any error). Summarise in chat: verdict, counts by severity, top three rules broken. Stop here.
7. **Fix mode, plan:** list the safe fixes you'll apply (rule ID, files, count) and the commands you'll run, plus the manual items you won't touch. Ask the user to confirm before changing any file, because even formatting churns diffs that others may be reviewing.
8. **Fix mode, apply:** after confirmation, apply only safe fixes, preferring the project's formatter or linter in fix mode over hand edits. Review the resulting diff and revert anything that changes behaviour or touches a manual rule. Run the build and tests if a command is known. Re-run the check on the changed files and write the report with the *Fixes applied* section filled in.
9. **Template requests:** when asked to generate code from an approved template or reusable component, find it (the path the user gives, or the templates and components listed in the project rules), follow it exactly, fill in names that obey the packs, then run step 4 on the result and fix any violations before you hand it over.

## Output
- `docs/sdlc/reviews/standards-<YYYY-MM-DD>.md` (under `paths.docs` from the profile), using [assets/standards-report.md](assets/standards-report.md). Add `-2`, `-3` if a report for that date already exists.
- In fix mode, the same report also lists the fixes applied and the manual items left, and the source files are changed only after the user's confirmation.
- A short chat summary: verdict, counts by severity, and the report link.

## Guardrails
- Check mode never changes source files. Fix mode changes files only after the user confirms the plan in this conversation.
- Apply only fixes marked **safe**. Renaming public APIs, changing exception handling, restructuring code and anything else that could change behaviour stays on the manual list.
- Format only the files in scope. Never reformat the whole repository as a side effect.
- Don't report functional defects as standards violations. Note them briefly and point to **ey-code-review**.
- Cite only rule IDs that exist in the loaded packs or project rules. Severity comes from the rule (or its project override), not from your judgement.
- Never paste secret values into the report. Give the location and redact the value.
- Don't edit the vendored packs under `references/packs/`. Project-specific changes go in `.ey-agents/standards/`.

## Works with
- **ey-code-health-scan** (Accelerator Toolkits): if the skill is available, run its script as that skill describes and use its function length and complexity metrics as evidence for `EY-GEN-006`. If it isn't, continue with manual review and mention that installing it would add deterministic complexity measurement.
- **ey-secrets-scan**: if the skill is available, run its script as that skill describes and cite its findings under `EY-GEN-020` and `EY-SEC-018`. If it isn't, continue with manual review and mention that installing it would add deterministic secret scanning.
- **ey-code-review**: cites these rule IDs for standards findings in its review report.
- **ey-code-generation**, **ey-ui-development**, **ey-api-development**: load these packs when writing new code.
- **ey-code-optimization**: takes the manual structural items (long functions, deep nesting) when the user wants them refactored.
