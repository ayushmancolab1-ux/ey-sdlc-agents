---
name: ey-ui-development
description: >-
  Builds reusable, accessible UI components, screens and frontend logic in the project's UI framework
  (React, Angular, Vue or Salesforce Lightning Web Components) following the design system,
  state-management and accessibility (WCAG 2.2 AA) conventions. Use when the user asks to build a
  screen, page, form or component, convert a mockup or Figma design to code, or add frontend behaviour.
  Not for backend APIs (use ey-api-development).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "02-code-development"
  owner: "ey-sdlc-agents"
---

# UI Development Agent
Builds accessible, reusable components and screens that reuse the project's design system and come with component tests.

## When to use
- "Build the customer details page", "make a reusable date-range picker", "add a search form".
- Converting a mockup, screenshot or Figma design into components.
- Adding frontend behaviour: validation, loading and error states, client-side state, routing.
- Building or changing a Lightning Web Component in a Salesforce DX project.

## When not to use
- REST or GraphQL endpoints, backend services or integrations: use **ey-api-development**.
- Business logic with no UI (services, domain rules, batch jobs): use **ey-code-generation**.
- Restyling or renaming code only to meet conventions: use **ey-coding-standards**.
- Diagnosing a broken screen or failing component test: use **ey-defect-resolution**.
- Reviewing someone else's UI change: use **ey-code-review**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Identify the UI framework, component library, styling approach, state library and test tools from `package.json` (or `sfdx-project.json` and `lwc/` folders for Salesforce).
- Find the input: a story with acceptance criteria, a design or mockup, or the user's description. Ask for the missing states (empty, error, loading) if the design doesn't show them.

## Workflow
1. **Inventory what exists.** Search the repo's component library, shared folder and design-system package for components that already do the job or most of it (buttons, inputs, tables, modals, form fields). For LWC, check base components (`lightning-*`) first. Reuse beats rebuild: a new button that looks nearly the same as the house one is a maintenance and accessibility liability.
2. **Plan the component tree.** Split the screen into **container** components (data fetching, state, side effects) and **presentational** components (props in, events out, no I/O). Show the tree with each component's props and events, and the files you'll create, before writing code for anything larger than one component.
3. **Type the contract.** Define props and emitted events with types (TypeScript interfaces, Angular `input()`/`output()`, Vue `defineProps`, LWC `@api` with JSDoc). Keep props minimal and serialisable; pass callbacks or events, not service instances.
4. **Implement with design tokens.** Use the design system's components, tokens and spacing scale; no hardcoded colours, font sizes or magic pixel values. Follow the repo's state approach (local state, context, store, signals, LDS/wire). Keep API calls in a service or hook, not in presentational components.
5. **Handle every state.** For each data-driven view, render loading, empty, error (with a retry where it makes sense), partial and success states. Disable double submission. Show validation messages next to the field and in a summary on submit.
6. **Make it accessible.** Work through [accessibility (WCAG 2.2 AA)](references/accessibility-wcag22.md): semantic elements, labels, keyboard operation, visible focus, focus management on route changes and dialogs, contrast, target size and announcements for async updates.
7. **For LWC**, follow [LWC guidelines](references/lwc-guidelines.md): base components and SLDS, `@wire` with LDS where possible, Lightning Locker / LWS-safe DOM access, events that bubble correctly, and Jest tests with `@salesforce/sfdx-lwc-jest`.
8. **Write component tests** from [the component test template](assets/component-test-template.md): render, user interaction, each state, and an accessibility assertion where the tooling exists (jest-axe, Angular CDK a11y, `sa11y` for LWC). Query by role and label, not by CSS class.
9. **Run the checks.** Run lint, type check and tests from the profile or `package.json` scripts (`npm run lint`, `npm test`, `ng test`, `npm run test:unit` for LWC). Fix failures caused by your change.
10. **Self-check** against the [component checklist](references/component-checklist.md), then summarise: components created or reused, states covered, accessibility checks done, test results and anything not verified (for example, screen-reader testing that needs a human).

## Output
- Component, style and test files in the repository, following its existing structure.
- A short chat summary: the component tree, reused vs new components, the state and accessibility coverage, and test results.

## Guardrails
- Don't add a UI library, icon set or state library without saying why and asking first.
- No secrets, API keys or environment URLs in frontend code; it ships to every browser.
- Never render untrusted HTML without sanitising it (`dangerouslySetInnerHTML`, `[innerHTML]`, `v-html`, `lwc:dom="manual"`).
- Don't remove focus outlines, use colour alone to convey meaning, or use `div` click handlers in place of buttons and links.
- Stay within the story's scope; note design-system gaps as follow-ups instead of forking components.

## Works with
- **ey-api-development**: builds or changes the endpoints the screen calls; agree the contract first.
- **ey-code-generation**: builds business logic that sits behind the UI.
- **ey-test-case-generation**: adds end-to-end tests (Playwright) for the full journey.
- **ey-code-review**: reviews the change before the code gate.
