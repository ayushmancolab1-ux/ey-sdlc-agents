---
name: ey-threat-modeling
description: >-
  Threat-models a system or feature at design time: draws the data-flow diagram in Mermaid with
  processes, data stores, external entities and trust boundaries, applies STRIDE to every element and
  flow, rates each threat for likelihood and impact, proposes mitigations mapped to security controls,
  and records residual risk in a threat register for owner sign-off. Use when the user asks for a threat
  model, STRIDE analysis, data-flow diagram with trust boundaries, abuse or misuse cases, an architecture
  security review before build, or security requirements for a design. Reads architecture notes, ADRs
  and designs in docs/sdlc/design/. Not for testing code that already exists or OWASP scans (use
  ey-security-testing), hunting leaked credentials (use ey-secrets-scan) or project delivery risks (use
  ey-raid-log).
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "01-discovery-design"
  owner: "ey-sdlc-agents"
---

# Threat Modeling Agent
Finds what could go wrong with a design before it is built, and records how each threat is mitigated or knowingly accepted.

## When to use
- "Threat model the payments integration", "do a STRIDE analysis of this architecture".
- "Draw the data-flow diagram with trust boundaries."
- "What are the abuse cases for the file upload feature?"
- A design adds authentication, external integrations, personal data, payments, file handling or admin functions.
- The SDLC orchestrator needs security evidence for the Design gate.

## When not to use
- Reviewing or scanning code that already exists for vulnerabilities: use **ey-security-testing**.
- Searching the repository for leaked keys and passwords: use **ey-secrets-scan**.
- Schedule, budget or staffing risks: use **ey-raid-log**.
- Choosing the architecture itself: use **ey-solution-architect**, then threat-model its output here.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Read the architecture and design in `docs/sdlc/design/` (C4 diagrams, ADRs, technical designs, the data model and its PII classification). If there is none, ask the user to describe components, data and users, or run ey-solution-architect first.
- Fix the scope: which system, which release, what is out of scope (for example the hosting platform's own controls).
- Load the [STRIDE guide](references/stride-guide.md) for categories, rating and the register template.

## Workflow
1. **Describe the system**: purpose, users and roles, valuable assets (data, credentials, money, availability) and security assumptions such as "the identity provider is trusted".
2. **Draw the data-flow diagram** in Mermaid: external entities, processes, data stores and data flows, with each trust boundary as a labelled subgraph. Number every element and flow (`P1`, `DS1`, `F3`) so threats can refer to them.
3. **Apply STRIDE per element**: Spoofing, Tampering, Repudiation, Information disclosure, Denial of service and Elevation of privilege, using the per-element applicability table in [the STRIDE guide](references/stride-guide.md). Look hardest at flows that cross a trust boundary.
4. **Write each threat** as a specific scenario: attacker, entry point, action and consequence. Generic threats ("an attacker could hack the API") are not useful; drop or sharpen them.
5. **Rate** each threat for likelihood and impact on the scale in the guide, before mitigation.
6. **Mitigate.** For each threat, name existing controls found in the design, then propose missing ones as concrete, testable requirements (for example "validate the JWT audience and issuer on every request"), mapped to an OWASP ASVS requirement or the project's control framework where possible.
7. **Record residual risk** after mitigation and a proposed treatment: mitigate, accept (needs a named risk owner), transfer or avoid.
8. **Turn mitigations into work**: list the security requirements to add to stories, and the checks ey-security-testing should run after build.
9. **Write the threat model** and summarise in chat: number of threats by rating, the top five, open questions and items needing acceptance.

## Output
- `docs/sdlc/design/threat-model-<system>.md`: scope, assets, assumptions, the Mermaid data-flow diagram, the threat register, security requirements and the residual risks needing sign-off.

## Human gate
Residual risk is accepted by a person, never by the agent. Post the high and medium residual risks with proposed treatments, then ask:

*"Threat model for <system>: reply **approve**, **accept risk T-<id> (owner: …)**, or **request changes: …**"*

If the SDLC orchestrator is running, it records the decision in `docs/sdlc/JOURNEY.md`.

## Guardrails
- Design-time only. Don't probe, scan or attack running systems, URLs or IP addresses.
- Don't mark a threat mitigated unless the control is in the design or the user confirms it exists; say "assumed" otherwise.
- Don't copy secrets, real hostnames or customer data into the model; describe them generically.
- Don't rate a threat Low just because no mitigation is easy; rate it honestly and propose acceptance.

## Works with
- **ey-solution-architect** and **ey-technical-design**: supply the architecture and designs to model.
- **ey-data-modeling**: supplies the PII classification that marks high-value data stores.
- **ey-requirements-analyst**: adds the security requirements to stories.
- **ey-security-testing**: verifies the mitigations in code after build.
- **ey-raid-log**: tracks accepted residual risks alongside delivery risks if the project wants one list.
- **ey-sdlc-orchestrator**: records the Design gate decision.
