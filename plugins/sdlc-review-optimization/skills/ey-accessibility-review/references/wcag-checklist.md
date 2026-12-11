# WCAG 2.2 AA checklist for code review

Criteria are grouped in review order. The number is the WCAG success criterion to cite. "Code" means you can decide it by reading code; "Manual" means it needs a person with assistive technology.

## Severity scale

| Severity | Meaning | Example |
|---|---|---|
| Critical | A user group cannot complete the task | Submit button not reachable by keyboard; modal traps focus with no exit |
| Serious | The task is very hard or error-prone | Form errors not announced; text contrast 2.8:1 |
| Moderate | Friction or confusion, with a workaround | Redundant link text "click here"; heading level skipped |
| Minor | Best practice, small impact | Decorative image has a non-empty alt |

## 1. Structure and semantics
- [ ] 1.3.1 Info and relationships (Code): headings use `h1`–`h6` in order; lists use `ul`/`ol`; tables have `th` with `scope`; landmarks (`header`, `nav`, `main`, `footer`) are present once each where expected.
- [ ] 1.3.2 Meaningful sequence (Manual): DOM order matches visual order; no CSS `order` or absolute positioning that scrambles reading order.
- [ ] 2.4.2 Page titled (Code): each route sets a unique `<title>`.
- [ ] 3.1.1 Language of page (Code): `<html lang>` set.
- [ ] 4.1.2 Name, role, value (Code): interactive elements are native (`button`, `a href`, `input`, `select`); custom widgets follow the ARIA Authoring Practices pattern with correct role, state and keyboard model.

## 2. Names and labels
- [ ] 1.1.1 Non-text content (Code): informative images have meaningful `alt`; decorative images have `alt=""` or are CSS backgrounds; icon-only buttons have an accessible name (`aria-label` or visually hidden text).
- [ ] 2.4.4 Link purpose (Code): link text makes sense on its own or with its sentence.
- [ ] 2.4.6 Headings and labels (Code): labels describe the purpose.
- [ ] 2.5.3 Label in name (Code): the accessible name contains the visible label text.

## 3. Keyboard and focus
- [ ] 2.1.1 Keyboard (Code): everything clickable works with the keyboard; no `onClick` on `div`/`span` without role, `tabIndex=0` and key handlers (better: use `button`).
- [ ] 2.1.2 No keyboard trap (Code + Manual): dialogs trap focus while open and release it on close; `Esc` closes them.
- [ ] 2.4.3 Focus order (Code): no positive `tabindex`; focus moves into a dialog on open and back to the trigger on close.
- [ ] 2.4.7 Focus visible (Code): no `outline: none` without a replacement `:focus-visible` style.
- [ ] 2.4.11 Focus not obscured (Code + Manual): sticky headers, footers and cookie banners don't cover the focused element.
- [ ] 2.4.1 Bypass blocks (Code): skip link or landmarks.

## 4. Forms and errors
- [ ] 1.3.5 Identify input purpose (Code): personal-data inputs use the right `autocomplete` value.
- [ ] 3.3.1 Error identification (Code): errors are shown in text, tied to the field with `aria-describedby`, and the field has `aria-invalid="true"`.
- [ ] 3.3.2 Labels or instructions (Code): every input has a `<label for>` or equivalent; placeholder is not the only label; required fields are indicated in text.
- [ ] 3.3.7 Redundant entry (Code): information already entered in the same process is pre-filled or selectable.
- [ ] 3.3.8 Accessible authentication (Code): no cognitive test (puzzle, transcription) without an alternative; paste and password managers are allowed.
- [ ] 4.1.3 Status messages (Code): success, error and loading messages use `role="status"` or `role="alert"` (or an `aria-live` region present before the update).

## 5. Colour and contrast
- [ ] 1.4.1 Use of colour (Code): colour is not the only way to show state, errors or links in text.
- [ ] 1.4.3 Contrast minimum (Code): text 4.5:1; large text (24px, or 18.66px bold) 3:1. Check hover, focus, disabled-looking-but-active and dark-theme states.
- [ ] 1.4.11 Non-text contrast (Code): input borders, focus indicators and icons that carry meaning 3:1 against adjacent colours.

## 6. Motion, timing and media
- [ ] 2.2.1 Timing adjustable (Code): session timeouts warn and allow extension.
- [ ] 2.2.2 Pause, stop, hide (Code): auto-moving content over 5 seconds can be paused.
- [ ] 2.3.1 Three flashes (Code): nothing flashes more than three times a second.
- [ ] Reduced motion (best practice, supports 2.3.3 at AAA): non-essential animation is disabled under `prefers-reduced-motion: reduce`.
- [ ] 1.2.2 / 1.2.5 Captions and audio description (Code): video has captions and, where needed, audio description.

## 7. Reflow, resize and targets
- [ ] 1.4.4 Resize text (Code): sizes in `rem`/`em`; no fixed heights that clip text at 200% zoom.
- [ ] 1.4.10 Reflow (Code + Manual): usable at 320 CSS px wide without horizontal scrolling (data tables excepted).
- [ ] 1.4.12 Text spacing (Code): no fixed-height containers that clip when spacing increases.
- [ ] 1.4.13 Content on hover or focus (Code): tooltips are dismissible with `Esc`, hoverable and persistent.
- [ ] 2.5.7 Dragging movements (Code): any drag action has a single-pointer alternative.
- [ ] 2.5.8 Target size minimum (Code): pointer targets at least 24×24 CSS px or spaced so a 24px circle doesn't overlap another target.

## Framework notes
- **React**: `htmlFor` not `for`; fragments can break list semantics; manage focus with refs after route changes.
- **Angular**: use CDK `FocusTrap`, `LiveAnnouncer` and `cdkFocusInitial`; bind `[attr.aria-*]`.
- **Vue**: `v-bind` ARIA attributes; move focus in `nextTick` after DOM updates.
- **LWC**: prefer `lightning-*` base components (they carry ARIA); shadow DOM blocks `aria-labelledby` across components, so pass labels as properties.

## Report template

```markdown
# Accessibility review: <scope>
| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Standard | WCAG 2.2 AA |
| Scope | <components, pages or branch> |
| Tools run | <axe / lint / pa11y and result, or "none available"> |
| Verdict | Pass / Pass with issues / Fail |

## Summary
Critical: n · Serious: n · Moderate: n · Minor: n

## Findings
### A11Y-1 <short title> (Serious)
- **Criterion:** 1.4.3 Contrast (Minimum)
- **Where:** `src/components/Button.tsx:12`
- **Affects:** low-vision users
- **Problem:** <what and the measured value>
- **Fix:** <code snippet>

## Needs manual testing
| Step | Assistive technology | Expected result |
|---|---|---|

## Not checked
<criteria out of scope and why>
```
