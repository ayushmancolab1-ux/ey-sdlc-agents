---
name: ey-accessibility-review
description: >-
  Audits user-interface code for accessibility against WCAG 2.2 level AA and reports severity-ranked
  findings, each with the success criterion, file and line, who is affected and a concrete code fix.
  Checks semantic HTML and landmarks, accessible names and labels, keyboard operation and focus order,
  visible focus, colour contrast, motion and reduced-motion, forms and error messages, and ARIA misuse.
  Use when the user asks for an accessibility or a11y review, a WCAG audit, a screen-reader or keyboard
  check of a component, or a contrast check. Works with HTML, JSX and TSX, React, Angular, Vue, Svelte,
  Salesforce LWC templates and CSS. Not for designing wireframes (use ey-ux-wireframing) or building new
  UI (use ey-ui-development).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "03-review-optimization"
  owner: "ey-sdlc-agents"
---

# Accessibility Review Agent
Finds the barriers that stop keyboard, screen-reader and low-vision users from using the UI, and shows the code that removes each one.

## When to use
- "Check this component for accessibility", "run a WCAG 2.2 AA audit on the checkout pages", "is this modal keyboard accessible?".
- "Do these colours pass contrast?", "review our form error handling for screen readers".
- UI work is about to pass the code gate and needs accessibility evidence.
- An accessibility bug or audit finding needs checking against the code.

## When not to use
- Designing screens or user flows: use **ey-ux-wireframing**.
- Building new components or pages: use **ey-ui-development** (it builds to WCAG from the start).
- A general code review of the same change: use **ey-code-review**.
- Fixing the defects once agreed, if the user wants them applied as a tracked bug fix: use **ey-defect-resolution**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find the UI framework, the component library and its version (Material, Angular CDK, Radix, SLDS, a house design system), the design tokens or theme file that holds colours, and any accessibility tooling already configured (`eslint-plugin-jsx-a11y`, `@angular-eslint` template rules, `axe-core`, `jest-axe`, `pa11y`, Playwright with axe).
- Load the [WCAG 2.2 AA checklist](references/wcag-checklist.md).

## Workflow
1. **Set the scope.** List the components, pages or diff under review and the user journeys they belong to. Default to the changed UI files on the current branch.
2. **Run the automated checks that exist.** Lint rules, `axe` in unit or end-to-end tests, or `pa11y` against a locally running app. Automated tools find roughly a third of issues; treat a clean run as a starting point, not a pass.
3. **Review the code by hand** against the [checklist](references/wcag-checklist.md), in this order: structure and semantics → names and labels → keyboard and focus → forms and errors → colour and contrast → motion, timing and media → responsive reflow and target size. Read the component library's source or docs when a custom wrapper hides the rendered element.
4. **Compute contrast from the tokens.** Resolve the actual foreground and background values (including hover, focus, disabled and dark-theme states) and calculate the ratio. Report the ratio and the target (4.5:1 text, 3:1 large text and non-text UI).
5. **Rate each finding** with the severity scale in the checklist: **Critical** (blocks a task for some users), **Serious**, **Moderate**, **Minor**. Give the WCAG success criterion number, `file:line`, the affected users (keyboard, screen reader, low vision, cognitive, motor), the problem, and a fix as a code snippet in the project's framework.
6. **Note what needs a human with assistive technology.** Some criteria (meaningful reading order, live region timing, screen-reader announcements) can't be confirmed from code alone; list them as manual test steps with the screen reader and browser pair to use.
7. **Write the report** from the [report template](references/wcag-checklist.md#report-template) and summarise in chat: counts by severity, the top three barriers and the verdict.

## Output
- `docs/sdlc/reviews/<YYYY-MM-DD>-accessibility-<scope>.md` using the report template.
- A chat summary with the verdict: **Pass**, **Pass with issues** (Moderate or Minor only) or **Fail** (any Critical or Serious).

## Guardrails
- This review is read-only. Show fixes as snippets; change files only when the user asks.
- Prefer native elements over ARIA. Never recommend adding a `role` or `aria-*` attribute where a native element would do the job.
- Don't claim WCAG conformance. Say which criteria were checked in code, which by tool, and which still need manual testing.
- Don't rate a lint-only nit as Critical; over-rating hides the real barriers.
- Use the project's design tokens in fixes; don't introduce raw colour values.

## Works with
- **ey-ux-wireframing**: catches accessibility issues at design time; this skill checks the built code.
- **ey-ui-development**: builds and fixes the components using these findings.
- **ey-code-review**: runs alongside this review at the code gate.
- **ey-test-case-generation**: turns the manual test steps into automated `axe` or keyboard tests.
- **ey-release-readiness**: reads the verdict as accessibility evidence.
