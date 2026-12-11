# Wireframe kit

## Journey map table
| Stage | User action | Touchpoint | Thinking / feeling | Pain point | Opportunity | In scope |
|---|---|---|---|---|---|---|

## Task flow (Mermaid)
```mermaid
flowchart TD
  A([Start: email link]) --> B[Sign-in]
  B -->|valid| C[Dashboard]
  B -->|invalid| B1[Sign-in: error state]
  C --> D{Has open requests?}
  D -->|no| E[Dashboard: empty state]
  D -->|yes| F[Request list]
```
Use rounded nodes for entry and exit, rectangles for screens or states, diamonds for decisions. Name screens consistently with the screen list.

## ASCII wireframe conventions
```text
+--------------------------------------------------------------+
| [Logo]   Requests   Reports                     [Account v]  |  <- header / nav landmark
+--------------------------------------------------------------+
| H1: My requests                              [ + New request ]|
|--------------------------------------------------------------|
| Search [__________________] [Search]   Filter: (Status v)    |
|--------------------------------------------------------------|
| Ref      | Title                  | Status    | Updated      |
| REQ-0012 | Replace laptop charger | Open      | 2 days ago   |
| REQ-0009 | Access to finance app  | Approved  | 1 week ago   |
|--------------------------------------------------------------|
|                     < Prev  1 2 3  Next >                    |
+--------------------------------------------------------------+
```
| Symbol | Meaning |
|---|---|
| `[Label]` | Button or link |
| `[____]` | Text input |
| `(Option v)` | Select or dropdown |
| `( ) / (*)` | Radio, unselected / selected |
| `[ ] / [x]` | Checkbox |
| `{img: description}` | Image placeholder with alt-text intent |
| `H1:` / `H2:` | Heading level |
| `<- note` | Annotation |

## States to cover per screen
| State | What to show |
|---|---|
| Empty | Why it is empty and the next action ("No requests yet. [Create request]") |
| Loading | Skeleton or progress indicator; what stays usable |
| Error: validation | Inline message next to the field plus a summary at the top |
| Error: system | Plain-language message, retry action, reference code; no stack traces |
| Partial | Some data failed or is still loading; what is shown and what is missing |
| Success | Confirmation and the next step |
| Permission denied | What the user can do instead, if roles differ |

## Static HTML option
One file, semantic elements only (`header`, `nav`, `main`, `h1`-`h3`, `form`, `label`, `button`, `table`), grey borders via a few inline CSS rules, no scripts, fonts, images or external links. Each state is its own `section` with an `h2` naming the state.

## Accessibility notes checklist
Record these per screen; they become acceptance notes for the build.
- [ ] Heading outline: one `h1`, logical `h2`/`h3` order.
- [ ] Landmarks: header, nav, main, footer; one `main` per page.
- [ ] Every input has a visible label; required fields and formats are stated in the label or hint.
- [ ] Focus order follows the visual order; where focus goes after submit, error and dialog close.
- [ ] Every action reachable by keyboard; no hover-only controls.
- [ ] Errors are announced (summary with links to fields) and don't rely on colour alone.
- [ ] Loading and success changes are announced to assistive technology.
- [ ] Touch targets at least 24 × 24 CSS pixels; primary actions larger.
- [ ] Images and icons have a stated text alternative or are marked decorative.
- [ ] Tables have headers; complex data has a text summary.
