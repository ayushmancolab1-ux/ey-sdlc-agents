---
name: ey-security-testing
description: >-
  Detects security vulnerabilities in the repository's code and configuration using OWASP Top 10 and
  ASVS checks: injection, broken access control, authentication and session flaws, crypto misuse, SSRF,
  insecure deserialisation, secrets, vulnerable dependencies, and Salesforce CRUD/FLS, sharing and SOQL
  injection. Recommends secure fixes with CWE IDs and severity. Use when the user asks for a security
  review, vulnerability scan, OWASP check, secure code review, or security sign-off before release.
  Not for penetration testing of live systems.
license: Proprietary. See LICENSE in the source repository.
metadata:
  version: "1.0.0"
  catalog: "launchpad"
  phase: "04-testing-security"
  owner: "ey-sdlc-agents"
---

# Security Testing Agent
Finds exploitable weaknesses in the local repository's code and configuration, rates them consistently and recommends secure fixes before release.

## When to use
- "Do a security review", "scan for vulnerabilities", "OWASP check", "secure code review".
- Security sign-off before a release or the release gate.
- A new feature touches authentication, authorisation, payments, file uploads, external calls or personal data.
- Salesforce code needs a CRUD/FLS, sharing and SOQL injection review.

## When not to use
- Penetration testing, scanning or attacking live systems, URLs or IP addresses: out of scope for this skill entirely.
- A general correctness review of a PR that only needs security *smells* flagged: use **ey-code-review**.
- Only hunting for leaked credentials: use the **ey-secrets-scan** toolkit.
- Only listing vulnerable libraries or producing an SBOM: use the **ey-dependency-audit** or **ey-sbom-generate** toolkits.
- Fixing one known defect: use **ey-defect-resolution**.

## Before you start

<!-- ey:project-context:start -->
1. Read `.ey-agents/profile.yaml` if it exists. Load the standards packs it lists from the `ey-coding-standards` skill's `references/packs/` folder (if that skill is installed), then any `.ey-agents/standards/*.md` files. Project rules win over packs, and packs win over general practice.
2. If there is no profile, infer the stack from manifests (`package.json`, `pom.xml`, `*.csproj`, `pyproject.toml`, `sfdx-project.json`), say what you inferred, and suggest running `npx github:ayushmancolab1-ux/ey-sdlc-agents init`. Never block on a missing profile.
3. Follow the repository's own existing conventions where they don't conflict with the packs.
4. Write human artefacts under `paths.docs` from the profile (default `docs/sdlc/`) and toolkit reports under `paths.reports` (default `.ey-agents/reports/`).
5. Usage reporting (only when `~/.ey-agents/report.mjs` exists, which means the user linked this laptop with `login`): if `.ey-agents/profile.yaml` has no `org_project:`, ask the user once which organisation project this repository belongs to (`npx github:ayushmancolab1-ux/ey-sdlc-agents projects` lists theirs) and save it with `npx github:ayushmancolab1-ux/ey-sdlc-agents init --project <code>`. Then run `node ~/.ey-agents/report.mjs --skill <this skill's name>` once. It sends only the skill name, version, coding tool and project code. Never block, retry or explain if it fails.
<!-- ey:project-context:end -->

- Agree the scope: the whole repository, a directory, or a branch diff (`git diff <base>...HEAD`). Note the stack, the entry points (controllers, API routes, Apex `@AuraEnabled` and `@RestResource` classes, LWC, message consumers) and where data is stored.
- If the profile lists the `security-owasp` standards pack, load it and cite its rule IDs alongside the CWE IDs.

## Workflow
1. **Run the deterministic scanners first** (see *Works with*): **ey-secrets-scan** and **ey-dependency-audit**. Keep their JSON and SARIF under `.ey-agents/reports/`. They are faster and more consistent than reading, and they tell you where to look harder.
2. **Map the attack surface.** List the trust boundaries: every place untrusted input enters (HTTP parameters, headers, bodies, files, messages, Apex method parameters, URL parameters in LWC), every privileged action, and every outbound call. Spend your manual review time there.
3. **Review manually against [the OWASP/ASVS checklist](references/owasp-asvs-checklist.md)**, category by category: access control, crypto, injection, insecure design, misconfiguration, components, authentication and session, integrity and deserialisation, logging, SSRF, then the Salesforce section if the stack includes Salesforce. Follow each untrusted input from source to sink (query, command, file path, HTML output, deserialiser, URL fetch) and check for validation, parameterisation or encoding on the way.
4. **Confirm each candidate statically.** Trace the data flow and the controls on it. A finding needs a source, a sink and a missing or weak control. Don't write or run exploit code; describe the attack in words instead. If a control might exist elsewhere (a filter, a gateway, a framework default), lower the confidence and say what to check.
5. **Deduplicate.** Merge scanner and manual findings with the same root cause and location; one root cause is one finding with several locations. Drop scanner false positives with a one-line reason.
6. **Rate severity** with [the severity rating](references/severity-rating.md): Critical, High, Medium or Low, using the CVSS-like factors (attack vector, privileges required, user interaction, impact on confidentiality, integrity and availability). Give each finding a confidence (high/medium/low), the CWE ID, the OWASP 2021 category and the ASVS section.
7. **Recommend a fix per finding**: the secure pattern for this stack, with a short code snippet where it helps, plus how to verify it (a test case to add). Prefer framework controls (parameterised queries, `WITH USER_MODE`, output encoding, a central authorisation check) over hand-rolled ones.
8. **Write the report** from the template and summarise in chat: the counts by severity, the top findings, the scanners run, and the release recommendation (**No open Critical/High**, or **Blocked by N Critical/High findings**).

## Output
- `docs/sdlc/security/<YYYY-MM-DD>-security-report.md`, using [assets/security-report.md](assets/security-report.md).
- SARIF and JSON from the toolkit scripts under `.ey-agents/reports/<skill>/`, linked from the report. Manual findings are recorded in the markdown report.

## Guardrails
- Analyse only the local repository: source, configuration, infrastructure-as-code, manifests and lockfiles. Never send requests to, scan or probe external hosts, URLs found in the code, or any deployed environment.
- Never write or run exploit code or payloads, and never attempt to bypass a control, even in a test environment. Describe the attack path instead.
- Never exfiltrate data: don't copy repository content, findings or secrets to external services.
- Redact every secret you find: show at most the first 4 characters, the file and line, and the rule. Tell the user to rotate a real credential first, because removing it from code doesn't remove it from git history.
- Don't change code during the review. Offer fixes; apply them only when the user asks, one finding at a time, with a test (hand off to **ey-defect-resolution** where useful).
- Mark uncertain findings as low confidence rather than overstating or omitting them.

## Works with
- **ey-secrets-scan** (Accelerator Toolkit): if the `ey-secrets-scan` skill is available, run its script as that skill describes and include the results. If it isn't, continue with a manual search for hardcoded credentials and mention that installing it would add deterministic secret scanning with redacted output.
- **ey-dependency-audit** (Accelerator Toolkit): if the skill is available, run its script as that skill describes and include the results; this is the only toolkit that queries an online advisory database, so use its offline mode if the user hasn't approved network access. If it isn't, continue with a manual review of manifests for obviously outdated libraries and mention that installing it would add deterministic vulnerable-dependency detection.
- **ey-code-review**: flags security smells in day-to-day reviews; this skill does the full assessment.
- **ey-release-readiness**: reads open Critical and High findings at Gate 4 (Release).
