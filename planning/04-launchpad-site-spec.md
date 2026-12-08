# 04 · Launchpad Website Specification

Reference visuals: `reference/03-skill-library-page.png` (structure and density), `reference/04-target-layout-sketch.png` (your annotated target), `reference/01-agent-catalogue-slide.png` (phase grouping, icons, outcome strips).

## 1. Stack and hosting
- **Astro** (static output) + plain CSS with design tokens (no UI framework needed). Small islands of vanilla TypeScript for search, the tool picker and the bundle tray. Client-side zips use **JSZip** (bundled; no CDN at runtime).
- Data comes only from `src/data/registry.json`, produced by `tools/build_registry.py`. No hand-written content per agent on the site.
- Deploy: GitHub Pages via `pages.yml`. Optional Azure Static Web Apps + Entra ID SSO for "sign in to download" (phase 2, see `01 §10`).
- Must work fully offline after load, with no third-party trackers or fonts from external CDNs.

## 2. Brand and visual system

| Token | Value | Use |
|---|---|---|
| `--ey-yellow` | `#FFE600` | Primary action buttons (Download), active tab underline, focus accents, section rules (like the yellow rules on the slide) |
| `--ey-charcoal` | `#2E2E38` | Header band, primary text, button text on yellow |
| `--ey-grey-700` | `#4A4A55` | Secondary text |
| `--ey-grey-200` | `#DCDCE2` | Card borders, dividers |
| `--ey-grey-50` | `#F4F4F6` | Page sections, code-pill background |
| `--ey-white` | `#FFFFFF` | Card background |
| Status | success `#168736`, warning `#FF9831`, danger `#B9251C` | Badges only |

- Confirm these values against the official EY brand guidelines (the yellow and charcoal are the widely published values; the greys are proposals). Keep them in `styles/tokens.css` only.
- **Typography:** EYInterstate if a licensed web font file is supplied in `planning/reference/brand/fonts/`. Otherwise the system UI stack. Code pills use `ui-monospace`.
- **Logo:** use only the official file `planning/reference/brand/ey-logo.svg`, copied to `site/public/brand/`. **Don't draw, trace or approximate the EY logo.** If the file is missing, render a neutral placeholder box labelled "EY logo" and log a build warning.
- **Coding-agent icons:** the user supplies `planning/reference/brand/agent-icons/{claude-code,github-copilot,codex,antigravity,agentforce-vibes}.svg`. **Don't draw vendor logos.** If one is missing, fall back to a text chip with the tool label.
- **Contrast:** yellow buttons always carry charcoal text (never white). Text on white is ≥ 4.5:1. Visible focus ring: 2px charcoal outline + 2px yellow offset.
- **Light theme by default** (matches the reference page). An optional dark theme maps the background to charcoal and keeps yellow accents (like the slide).

## 3. Page: Home (`/`)

Top to bottom, mirroring the reference layout:

1. **Header band** (charcoal): EY logo (left) · product name "SDLC Agent Launchpad" · right side: links "Install guide", "GitHub", and later "Sign in".
2. **Hero:** H1 "SDLC Agent Launchpad". Subline: "**{N} agents** and **{M} accelerator toolkits**, configurable to HCL coding guidelines, your project's tech stack and industry best practice. Pick your coding agent, choose agents, install." Counts come from the registry.
3. **"How to install"** collapsible (same affordance as the reference page): 3 steps, with tabs per tool showing the CLI command and the manual unzip path.
4. **Choose your coding agent** (sticky on scroll, under the header): a segmented picker of 5 icon chips (Claude Code, GitHub Copilot, Codex, Antigravity, Agentforce Vibes) using the user's icons. The selection is saved in `localStorage` (wrapped in try/catch) and in the URL `?tool=`. It changes every download button, every command and the zip layout.
5. **Search** ("Search all {N+M} agents and toolkits"): client-side fuzzy match over name, display name, description and phase/kit. Results filter the grids in place.
6. **SDLC Agent Launchpad grid**, grouped by phase. Each phase has a header row styled like the slide: number in yellow (`02`), title (`Code Development`), a yellow rule beneath, and the phase **outcome strip** at the end of the group (charcoal pill with yellow text, e.g. "Faster, consistent builds with reusable UI, APIs and standards-aligned code"). A 3-column card grid on desktop, 2 on tablet, 1 on mobile.
7. **Agent Accelerator Toolkits** section (replaces "Browse by job" in the reference): H2 + one-line explainer ("Skills that ship executable Python scripts for deterministic scans, audits and reports. Requires Python 3.10+."). Tiles grid: kit title + skill count (same style as "Organic marketing 3,178"). Clicking a tile opens `/toolkits/<kit>`.
8. **Bundles** strip: "Full SDLC Journey", "Salesforce Delivery Pack", per-phase bundles. Each has an "Add bundle" button.
9. **Footer:** version, last build date, links to GitHub, governance and contributing pages, and the internal-use notice.

### Agent card (component `AgentCard`)
Layout matches the reference cards:
- Top-left: two-digit order number in yellow-on-charcoal or charcoal text (`01`). Top-right: phase tag pill in the "HOW TO AI" style, showing the short phase label (e.g. `CODE REVIEW`).
- Line icon (Lucide) in a circle (as on the slide) + **display name** (serif-weight heading like the reference, or EYInterstate bold).
- Invocation pill in monospace: `/ey-code-review` (shows `$ey-code-review` when Codex is selected).
- 2-line description (the card text from the catalogue).
- Footer row: **Download** button (yellow, full width, with the selected tool's icon on its left: "Download for Claude Code") + a checkbox "Add to bundle" (top-right corner of the card, or as a secondary button).
- Badges when they apply: `Draft standards` (pack placeholders present), `Uses toolkit`, `Salesforce`.
- The whole card except the controls links to `/agents/<name>`.

### Bundle tray (component `BundleTray`)
Sticky at the bottom whenever ≥ 1 item is selected: "{k} selected · for {tool icon + label}" · **Download bundle (.zip)** · **Copy install command** · Clear.
- The zip is built in the browser from `/downloads/skills/<name>/` files, laid out per `01 §7.3` for the chosen tool, and includes `EY-AGENTS-README.txt` and the profile template.
- Command: `npx github:<org>/ey-sdlc-agents add <names…> --tool <id>`. A "More options" popover offers `--global` and alternatives (`gh skill install …` per skill, `npx skills add … -a <agent>`).
- Selection persists across pages (localStorage + URL `?b=` list for sharing a bundle link).

## 4. Page: Agent detail (`/agents/<name>`)
- Breadcrumb: Launchpad / Phase / Agent.
- Title, card text, version, phase, badges, Download (per selected tool) and "Add to bundle".
- **What it does / When it triggers / When not to use:** from SKILL.md sections, rendered from the registry (the registry stores the parsed section text).
- **Install tabs:** one per tool, each with the CLI command, manual path (e.g. `.github/skills/ey-code-review/`) and how to invoke (`/ey-code-review`, `$ey-code-review`, or "ask naturally; it triggers on description").
- **Files:** a tree of the skill folder, with SKILL.md shown in a collapsible code block.
- **Works with:** linked chips to sibling agents and toolkits.
- **Changelog** for that skill (from `metadata.version` history in git, generated at build).

## 5. Page: Toolkit (`/toolkits/<kit>`)
- Kit header, explainer, requirements (Python version, optional tools such as `sf` and `git`).
- A card per skill: same AgentCard plus a "Scripts" list (script name, one-line purpose, example command) and a sample output excerpt (from a golden test fixture copied at build).
- "Add whole kit" button.

## 6. Page: Install guide (`/install`)
Per tool: prerequisites, project vs global scope, the folder each tool reads, how to verify (`/skills` list in Claude Code and Copilot CLI, `/skills` or `$` in Codex, the Customizations panel in Antigravity, the Skills panel in Agentforce Vibes), how to update and remove, and troubleshooting (duplicates, Python not found).

## 7. Accessibility, performance, quality bars
- WCAG 2.2 AA; full keyboard operation of the picker, cards, tray and accordion; `aria-live` announcements for "Added to bundle".
- Lighthouse: Accessibility ≥ 95, Performance ≥ 90, Best Practices ≥ 95.
- JS payload for the home page ≤ 60 KB gzipped (excluding JSZip, which loads lazily on the first bundle download).
- Responsive: 360px to 1920px; on mobile the picker becomes a horizontal scroll row and the tray collapses to an icon button with a count.
