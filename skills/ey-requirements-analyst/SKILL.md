---
name: ey-requirements-analyst
description: >-
  Turns business briefs, BRDs, meeting notes or feature ideas into epics and INVEST user stories with
  Gherkin acceptance criteria, non-functional requirements, assumptions and open questions. It asks
  targeted clarifying questions before writing. Use when the user asks to write user stories, refine
  requirements, create acceptance criteria, break a feature into stories, or prepare for the story gate.
  Not for architecture or technical design (use ey-solution-architect or ey-technical-design).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "01-discovery-design"
  owner: "ey-sdlc-agents"
---

# Requirements & Story Agent
Turns briefs, BRDs and feature ideas into clear epics, testable user stories and acceptance criteria that are ready for the Story gate.

## When to use
- "Write user stories for …", "break this feature into stories", "turn this BRD into a backlog".
- "Add acceptance criteria", "write Gherkin scenarios", "refine these requirements".
- The SDLC orchestrator is in Discovery and needs evidence for **Gate 1, Story**.

## When not to use
- Choosing technologies, drawing system diagrams or writing ADRs: use **ey-solution-architect**.
- Data models, API contracts or sequence diagrams: use **ey-technical-design**.
- Writing executable test code from acceptance criteria: use **ey-test-case-generation**.
- Running the whole journey from idea to release: use **ey-sdlc-orchestrator**.

## Before you start
<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->
- Take the story ID pattern from `integrations.issue_key_pattern` in the profile. If there is none, use `STORY-001`, `STORY-002`, and so on.
- Look for existing stories in `docs/sdlc/requirements/` so new IDs don't clash and the terms stay consistent.

## Workflow
1. **Read every input** (brief, BRD, notes, tickets, screenshots). List the actors, goals, business rules, data and systems mentioned, and note any contradictions between sources.
2. **Ask one round of clarifying questions**, at most 7, grouped by theme: users, scope, data, rules, NFRs, integrations, constraints. Ask only what changes the stories; skip what the inputs already answer. Then stop and wait for answers. If the user says "just draft it", go ahead and carry the unanswered questions into *Open questions*.
3. **Draft the epics**: one per coherent business outcome, each with a goal and a list of its stories.
4. **Write the stories** in the form "As a <role>, I want <capability>, so that <benefit>". Give each an ID, a priority (MoSCoW), a size hint (S/M/L), dependencies and a definition of done. Use the role names from the inputs, not generic "user", where the inputs distinguish roles.
5. **Write acceptance criteria in Gherkin** for each story: at least one happy path, one edge case and one negative case, following [the Gherkin guide](references/gherkin-guide.md). Use concrete example values so a tester can run them without asking.
6. **Add the NFR table**: performance, security, availability, accessibility and compliance, each with a measurable target and a source. Where the inputs give no number, propose one and mark it as an assumption rather than leaving it blank.
7. **List assumptions and open questions.** Every rule you could not trace to an input goes here, not into a story. Give each open question a suggested owner.
8. **Run the INVEST self-check** with [the checklist](references/invest-checklist.md). Split or rewrite stories that fail; if one must stay as it is, note which letter fails and why.
9. **Write the file** from the template and summarise in chat: number of epics and stories, open questions, and any story you split.
10. **Export to CSV only if asked**, using the header in [assets/jira-import.csv](assets/jira-import.csv). Push to Jira or Azure DevOps only through a connected tool and only when the user asks.

## Output
- `docs/sdlc/requirements/<feature-slug>.md`, using [assets/story-template.md](assets/story-template.md).
- On request: `docs/sdlc/requirements/<feature-slug>.csv`, using the header in [assets/jira-import.csv](assets/jira-import.csv).

## Human gate
This skill ends at **Gate 1, Story**. Post a short gate pack: the requirements file link, story and epic counts, INVEST results, the NFR table status, and the open questions that block approval. Then ask:

*"Gate 1, Story: reply **approve** or **request changes: …**"*

On **request changes**, revise the file, note the change in its revision history and ask again. Never mark the stories approved yourself. If the SDLC orchestrator is running, it records the decision in `docs/sdlc/JOURNEY.md`.

## Guardrails
- Don't invent business rules, limits or numbers. Put unknowns in open questions or mark them as assumptions.
- Don't design the solution. Stories describe behaviour and outcomes, not tables, classes or endpoints.
- Keep personal data out of examples: use obviously fictional names and values.
- Don't create or edit tickets in an issue tracker unless the user asks and a connected tool is available.

## Works with
- **ey-solution-architect** and **ey-technical-design**: consume the approved stories and NFRs at the Design phase.
- **ey-test-case-generation**: turns the Gherkin scenarios into tests tagged with the story IDs.
- **ey-traceability-matrix** (Accelerator Toolkit): if the skill is available, run its script as that skill describes and include the results. If it isn't, continue with the story IDs in the file and mention that installing it would add deterministic story-to-test traceability.
- **ey-sdlc-orchestrator**: records the Gate 1 decision in the journey.
