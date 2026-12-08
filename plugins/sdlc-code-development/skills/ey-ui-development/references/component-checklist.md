# Component checklist

Use this as the self-check before you report, and as the review list for UI pull requests. Framework-specific notes follow the general list.

## Reuse and structure
- [ ] Searched the design system and shared folder first; reused or extended an existing component where one fits.
- [ ] Container (data, state, effects) and presentational (props in, events out) responsibilities are separated.
- [ ] Each component does one job and stays under ~200 lines; larger ones are split.
- [ ] File names, folder placement and export style match neighbouring components.
- [ ] No business rules in components beyond display logic; shared logic lives in hooks, services or utilities.

## Props, events and types
- [ ] Props and events are typed; required vs optional is explicit with sensible defaults.
- [ ] Props are minimal and serialisable. No service instances or whole store objects passed down.
- [ ] Components don't mutate props; they emit events or call callbacks.
- [ ] Event and callback names describe intent (`onSave`, `select`), not implementation (`onClickButton2`).

## State and data
- [ ] Loading, empty, error, partial and success states are all rendered and tested.
- [ ] Errors are human-readable, actionable and offer a retry where it makes sense; raw server messages aren't shown.
- [ ] Forms prevent double submission and keep user input after a failed submit.
- [ ] Server state is fetched through the repo's data layer (React Query, NgRx, Pinia, LDS/`@wire`), not ad-hoc `fetch` in leaf components.
- [ ] Subscriptions, timers and listeners are cleaned up on unmount/destroy.
- [ ] Lists use stable keys (IDs, not array indexes) and long lists are paginated or virtualised.

## Styling and design system
- [ ] Uses design tokens (colour, spacing, typography, radius); no hardcoded hex values or magic pixels.
- [ ] Responsive from 320 px wide to desktop; no horizontal scrolling at 400% zoom for text content.
- [ ] Respects `prefers-reduced-motion` and the user's colour scheme if the design system supports it.
- [ ] Styles are scoped (CSS modules, component styles, Shadow DOM) and don't leak.

## Accessibility (detail in accessibility-wcag22.md)
- [ ] Semantic HTML first; ARIA only to fill gaps.
- [ ] Every input has a visible label; errors are linked with `aria-describedby`.
- [ ] Fully keyboard operable, logical tab order, visible focus, no keyboard traps.
- [ ] Contrast at least 4.5:1 for text and 3:1 for UI components and focus indicators.
- [ ] Async updates are announced (`aria-live` or role status/alert).

## Security
- [ ] No untrusted HTML rendered without sanitising.
- [ ] No secrets, tokens or environment URLs in source or bundled config.
- [ ] URLs built from user input are validated (no `javascript:` links).
- [ ] Sensitive data isn't stored in `localStorage` or logged to the console.

## Performance
- [ ] No expensive work on every render; memoise only where profiling or obvious cost justifies it.
- [ ] Large routes and heavy widgets are lazy-loaded.
- [ ] Images have dimensions and `alt`, and use the repo's image pipeline.

## Tests
- [ ] Render, interaction and each state are tested.
- [ ] Queries use role, label or text, not CSS classes or test IDs unless nothing else works.
- [ ] Network is mocked at the boundary (MSW, HttpTestingController, wire adapter mocks).
- [ ] An automated accessibility assertion runs where the tooling exists.

## Framework notes

### React
- Function components and hooks; follow the Rules of Hooks; no `useEffect` for derived state.
- Controlled form inputs through the repo's form library (React Hook Form, Formik) if present.
- `forwardRef` (or the ref prop in React 19) on reusable inputs so parents can manage focus.

### Angular
- Standalone components, `ChangeDetectionStrategy.OnPush`, signals or `async` pipe instead of manual subscriptions.
- Reactive forms with typed `FormGroup`; validators in one place.
- Use `takeUntilDestroyed()` for any remaining subscriptions.

### Vue
- `<script setup lang="ts">` with `defineProps`/`defineEmits`; composables for shared logic.
- `v-model` via `defineModel` for form components; avoid mutating props.

### Lightning Web Components
- See lwc-guidelines.md. Base components and SLDS first; `@api` props are read-only inside the component.
