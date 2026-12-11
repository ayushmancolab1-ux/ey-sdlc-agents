---
name: ey-ux-wireframing
description: >-
  Maps user journeys and task flows, then sketches low-fidelity wireframes as ASCII or markdown layouts
  or one static, unstyled HTML page, covering empty, loading, error, partial and success states with
  accessibility notes on headings, labels, focus order and announcements. Use when the user asks for
  wireframes, a user journey or task flow, screen sketches, a click-through outline, page layouts before
  anything is built, or the UX states a story needs. Works from stories in docs/sdlc/requirements/ and
  writes to docs/sdlc/ux/, with Mermaid for flows. Not for production UI components, styling or design
  tokens (use ey-ui-development) or a WCAG audit of built code (use ey-accessibility-review).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "01-discovery-design"
  owner: "ey-sdlc-agents"
---

# UX Wireframing Agent
Turns stories into journeys, task flows and low-fidelity wireframes that stakeholders can review before anyone writes UI code.

## When to use
- "Wireframe the onboarding flow", "sketch the screens for STORY-21".
- "Map the user journey for a customer disputing a payment."
- "What states does this page need?" (empty, loading, error, partial, success).
- The SDLC orchestrator is in Discovery and needs screen layouts before technical design or UI build.

## When not to use
- Writing React, Angular, LWC or other production components and styles: use **ey-ui-development**.
- Auditing built UI code against WCAG: use **ey-accessibility-review**.
- Writing the stories and acceptance criteria themselves: use **ey-requirements-analyst**.
- System or component architecture: use **ey-solution-architect** or **ey-technical-design**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Find the stories in `docs/sdlc/requirements/`. If there are none, ask for the users, their goal and the steps they take today.
- Check for an existing design system or screen inventory (a component library in the repo, a `docs/sdlc/ux/` folder). Reuse its names for components so wireframes map to what can be built.
- Ask which format the reviewers prefer: markdown/ASCII (default, diff-friendly) or a single static HTML file.

## Workflow
1. **Name the users and goals.** For each persona or role in the stories, write the goal, the trigger and what "done" looks like for them.
2. **Map the journey**: stages, user actions, touchpoints, pain points and opportunities, as a table. Mark which stages are in scope.
3. **Draw the task flow** for each in-scope goal as a Mermaid `flowchart`: entry points, screens, decisions, system responses and exits, including the unhappy paths from the acceptance criteria.
4. **List the screens** from the flow, each with its purpose, the story IDs it serves and the data it shows or collects.
5. **Wireframe each screen** using [the wireframe kit](references/wireframe-kit.md): layout regions, content hierarchy, controls and their labels. Keep it low fidelity: boxes, labels and real-sounding (fictional) copy, no colours, fonts or images.
6. **Cover every state** per screen: empty, loading, error (validation and system), partial data, success and permission-denied where roles differ. A screen without its states is not finished.
7. **Add accessibility notes** per screen with [the accessibility notes checklist](references/wireframe-kit.md#accessibility-notes-checklist): heading outline, landmarks, label text, focus order, keyboard paths, error announcement and target sizes.
8. **Trace back.** Check every acceptance criterion maps to a screen and state, and every screen maps to a story. List gaps as open questions.
9. **Write the file(s)** and summarise in chat: journeys, screen count, states covered, open questions.

## Output
- `docs/sdlc/ux/<feature-slug>.md`: personas and goals, journey map, Mermaid task flows, screen list, wireframes with states, accessibility notes, traceability and open questions.
- Optionally `docs/sdlc/ux/<feature-slug>.html`: one self-contained static file with grey boxes and semantic HTML, no scripts or external assets.

## Human gate
Stakeholders review wireframes before UI build. Post the screen list and open questions, then ask:

*"Wireframes for <feature>: reply **approve** or **request changes: …**"*

Mark the file *Draft* until approved.

## Guardrails
- Stay low fidelity. Don't pick brand colours, fonts or pixel sizes; that belongs to the design system and ey-ui-development.
- Don't invent business rules to fill a screen. Put unknowns in open questions.
- Use obviously fictional names and values in sample content; no real customer data.
- Don't use logos or brand images; mark the place with a labelled box.

## Works with
- **ey-requirements-analyst**: supplies stories and acceptance criteria; receives gaps found while wireframing.
- **ey-ui-development**: builds production screens from the approved wireframes.
- **ey-accessibility-review**: audits the built UI against the notes recorded here.
- **ey-technical-design**: uses the screen list and data per screen for API and component design.
- **ey-sdlc-orchestrator**: calls this skill during Discovery.
