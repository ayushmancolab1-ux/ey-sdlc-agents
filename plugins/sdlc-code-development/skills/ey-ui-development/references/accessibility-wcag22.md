# Accessibility checklist: WCAG 2.2 Level AA

The target is WCAG 2.2 AA (https://www.w3.org/TR/WCAG22/). This list turns the success criteria most often broken by component work into concrete checks. Automated tools (axe, sa11y, Lighthouse) catch roughly a third of issues, so the manual checks matter.

## How to check quickly
1. **Keyboard only:** unplug the mouse. Tab through the whole flow, operate every control with Enter/Space/arrow keys, open and close every dialog.
2. **Zoom:** 200% browser zoom and a 320 px wide viewport. Nothing is cut off or overlaps; no horizontal scroll for text.
3. **Automated scan:** jest-axe / @axe-core in component tests, sa11y for LWC, or the axe browser extension on the running page.
4. **Screen reader spot-check** (a human task; say if it wasn't done): NVDA or JAWS on Windows, VoiceOver on macOS/iOS, TalkBack on Android.

## Perceivable
| SC | Check |
|---|---|
| 1.1.1 Non-text content | Informative images have meaningful `alt`; decorative images have `alt=""` or are CSS backgrounds; icon-only buttons have an accessible name. |
| 1.3.1 Info and relationships | Headings use `h1`–`h6` in order; lists use `ul`/`ol`; tables have `th` with `scope`; form fields are grouped with `fieldset`/`legend` where related. |
| 1.3.2 Meaningful sequence | DOM order matches visual order; CSS reordering doesn't break reading or tab order. |
| 1.3.5 Identify input purpose | Personal-data fields use `autocomplete` (`name`, `email`, `tel`, `street-address`, ...). |
| 1.4.1 Use of colour | Colour isn't the only way to show state (errors also have an icon or text; links in text are underlined or otherwise distinct). |
| 1.4.3 Contrast (minimum) | Text contrast at least 4.5:1, or 3:1 for large text (24 px, or 18.66 px bold). |
| 1.4.4 Resize text | Text resizes to 200% without loss of content. Use `rem`/`em`, not fixed heights on text containers. |
| 1.4.10 Reflow | Works at 320 CSS px wide without two-dimensional scrolling (data tables and maps excepted). |
| 1.4.11 Non-text contrast | Input borders, icons that convey meaning, and focus indicators at least 3:1 against adjacent colours. |
| 1.4.12 Text spacing | No clipping when line height is 1.5, paragraph spacing 2x, letter spacing 0.12em, word spacing 0.16em. |
| 1.4.13 Content on hover or focus | Tooltips and popovers are dismissible (Esc), hoverable and persistent until dismissed. |

## Operable
| SC | Check |
|---|---|
| 2.1.1 Keyboard | Everything works by keyboard. Custom controls follow the WAI-ARIA Authoring Practices keyboard patterns (https://www.w3.org/WAI/ARIA/apg/). |
| 2.1.2 No keyboard trap | Focus can always leave a component; modals trap focus intentionally and release it on close. |
| 2.4.1 Bypass blocks | A "skip to main content" link or landmarks (`header`, `nav`, `main`). |
| 2.4.2 Page titled | Each route sets a unique, descriptive `document.title`. |
| 2.4.3 Focus order | Tab order follows the visual and logical order. No positive `tabindex`. |
| 2.4.4 Link purpose | Link text makes sense on its own or with its context ("View invoice 1042", not "click here"). |
| 2.4.6 Headings and labels | Headings and labels describe their content or purpose. |
| 2.4.7 Focus visible | Every focusable element shows a visible focus indicator. Never `outline: none` without a replacement. |
| 2.4.11 Focus not obscured (minimum) **(new in 2.2)** | The focused element isn't fully hidden by sticky headers, footers, cookie banners or chat widgets. Use `scroll-padding` for sticky regions. |
| 2.5.3 Label in name | The accessible name contains the visible label text (voice-control users say what they see). |
| 2.5.7 Dragging movements **(new in 2.2)** | Anything done by dragging (reorder, sliders, kanban) also works with single clicks or taps (move up/down buttons, input fields). |
| 2.5.8 Target size (minimum) **(new in 2.2)** | Pointer targets at least 24 x 24 CSS px, or with enough spacing that a 24 px circle around each doesn't overlap another target. |

## Understandable
| SC | Check |
|---|---|
| 3.1.1 Language of page | `<html lang="...">` is set. Parts in another language use `lang`. |
| 3.2.1 / 3.2.2 On focus, on input | Focusing or changing a field doesn't submit forms, navigate or move focus unexpectedly. |
| 3.2.6 Consistent help **(new in 2.2)** | Help links, contact details or chat appear in the same relative place on every page that has them. |
| 3.3.1 Error identification | Errors are described in text and the field is marked `aria-invalid="true"`. |
| 3.3.2 Labels or instructions | Visible labels on every input; required fields and formats are stated before input. Placeholder is not a label. |
| 3.3.3 Error suggestion | Messages say how to fix the error ("Enter a date as DD/MM/YYYY"). |
| 3.3.4 Error prevention (legal, financial, data) | Submissions are reversible, checked, or confirmed before they're final. |
| 3.3.7 Redundant entry **(new in 2.2)** | Information already entered in the same process is pre-filled or selectable, not asked for again. |
| 3.3.8 Accessible authentication (minimum) **(new in 2.2)** | Login doesn't require a cognitive test (remembering or transcribing). Allow paste and password managers; don't block `autocomplete` on credentials. |

## Robust
| SC | Check |
|---|---|
| 4.1.2 Name, role, value | Custom controls expose correct role, name and state (`aria-expanded`, `aria-selected`, `aria-checked`, `aria-pressed`). Prefer native elements, which get this for free. |
| 4.1.3 Status messages | Messages like "Saved", "3 results" or "Upload failed" are announced without moving focus: `role="status"` (polite) or `role="alert"` (urgent). The live region must exist in the DOM before its text changes. |

(4.1.1 Parsing was removed in WCAG 2.2.)

## Component patterns

### Forms
```html
<label for="email">Email address</label>
<input id="email" type="email" autocomplete="email" required
       aria-invalid="true" aria-describedby="email-hint email-error" />
<p id="email-hint">We'll send the receipt here.</p>
<p id="email-error">Enter an email address like name@example.com</p>
```
On submit with errors: show an error summary at the top that links to each field, and move focus to it.

### Dialogs
- Use the native `<dialog>` element with `showModal()`, or the design system's modal.
- On open: focus the first meaningful element (or the dialog title). On close: return focus to the trigger.
- `aria-labelledby` points at the visible title. Esc closes it. Background content is inert.

### Route changes in single-page apps
- Update `document.title`, then move focus to the main heading (with `tabindex="-1"`) or announce the new page in a live region.

### Loading and async results
- Show a visible indicator and set `aria-busy="true"` on the region being updated.
- Announce completion or failure in a status region.

### Icon buttons
```html
<button type="button" aria-label="Delete invoice 1042">
  <svg aria-hidden="true" focusable="false">...</svg>
</button>
```

### Data tables
- Use `<table>` with `<caption>`, `<th scope="col">`, and `aria-sort` on sortable headers. Sort controls are buttons inside the header cell.

## ARIA rules of thumb
1. Use a native element if one exists (`button`, `a href`, `input`, `select`, `details`).
2. Don't change native semantics (`<h2 role="button">` is wrong; put a button inside the heading).
3. Every interactive ARIA control must be keyboard operable.
4. Don't put `role="presentation"` or `aria-hidden="true"` on focusable elements.
5. Every interactive element needs an accessible name.
