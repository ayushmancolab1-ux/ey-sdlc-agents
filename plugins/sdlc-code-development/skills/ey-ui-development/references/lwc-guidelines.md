# Lightning Web Components guidelines

Defaults for LWC work in Salesforce DX projects. Project rules and the repository's own patterns take precedence.

## 1. Structure
- One folder per component under `force-app/main/default/lwc/<camelCaseName>/` with `.html`, `.js`, `.js-meta.xml`, optional `.css`, and `__tests__/<name>.test.js`.
- Component names are camelCase in folders and kebab-case in markup (`<c-account-summary>`).
- Set `apiVersion` in `.js-meta.xml` to the project's `sourceApiVersion`. Expose (`isExposed`) only components meant for App Builder, and list explicit `targets` and `targetConfigs`.
- Split container components (wire adapters, Apex calls, navigation) from presentational ones (props in, events out).
- Shared JS goes in a service component (a folder with only a `.js` file) and is imported as `c/<name>`.

## 2. Use the platform first
- Prefer base components (`lightning-input`, `lightning-datatable`, `lightning-record-edit-form`, `lightning-combobox`, `lightning-modal`). They bring SLDS styling, accessibility and FLS handling.
- Use SLDS utility classes and styling hooks (`--slds-c-*`, `--sds-c-*` where available) instead of custom CSS that overrides internals.
- Use Lightning Data Service before Apex:
  - `lightning-record-form` / `lightning-record-edit-form` for simple record UIs.
  - `getRecord`, `getFieldValue`, `updateRecord`, `createRecord` from `lightning/uiRecordApi`.
  - `getObjectInfo`, `getPicklistValues` from `lightning/uiObjectInfoApi` for labels and picklists.
- Import field and object references (`import NAME from '@salesforce/schema/Account.Name'`) instead of strings, so the platform tracks the dependency and blocks deletion of fields in use.
- Use custom labels (`@salesforce/label/c.X`) for user-facing text.

## 3. Data access with Apex
- Call Apex only when LDS can't do the job (aggregations, complex queries, multiple objects).
- Apex methods are `@AuraEnabled(cacheable=true)` for reads, so they can be wired and cached; mutating methods are not cacheable and are called imperatively.
- The Apex controller is `with sharing` and enforces CRUD/FLS (`WITH USER_MODE`, `AccessLevel.USER_MODE` or `Security.stripInaccessible`). Never trust the client to filter fields.
- Wired results are immutable: copy before modifying (`{ ...record }`, `structuredClone`).
- After a mutation, refresh with `refreshApex(this.wiredResult)` or `notifyRecordUpdateAvailable(recordIds)`.
- Handle both `data` and `error` from a wire; reduce errors to a readable message with a shared `reduceErrors` utility.

```js
import { LightningElement, api, wire } from 'lwc';
import { getRecord, getFieldValue } from 'lightning/uiRecordApi';
import TIER from '@salesforce/schema/Account.Tier__c';

export default class AccountTierBadge extends LightningElement {
    @api recordId;

    @wire(getRecord, { recordId: '$recordId', fields: [TIER] })
    account;

    get tier() {
        return getFieldValue(this.account.data, TIER);
    }
    get isLoading() {
        return !this.account.data && !this.account.error;
    }
}
```

## 4. Reactivity and state
- All fields are reactive; use `@track` only to observe mutations inside objects or arrays, or reassign a new object instead.
- `@api` properties are owned by the parent: don't reassign them inside the component; copy into a private field if you need a local version.
- Use getters for derived values instead of recalculating in `renderedCallback`.
- `renderedCallback` runs after every render: guard any one-time work with a flag, and never set reactive state unconditionally there (it causes render loops).
- Clean up listeners, intervals and message channel subscriptions in `disconnectedCallback`.

## 5. Events and communication
- Child to parent: `this.dispatchEvent(new CustomEvent('select', { detail: { id } }))`. Event names are lowercase, no hyphens, no `on` prefix.
- Keep `bubbles: false, composed: false` (the default) unless the event must cross shadow boundaries; widening it leaks internal events to unrelated components.
- Pass primitives or copies in `detail`, not live objects.
- Between unrelated components on a Lightning page, use Lightning Message Service (`lightning/messageService`) with a message channel, not `pubsub` or window events.
- Navigation through `NavigationMixin`; toasts through `lightning/platformShowToastEvent`; modals by extending `LightningModal`.

## 6. Security (Locker / Lightning Web Security)
- Don't query outside the component: use `this.template.querySelector`, never `document.querySelector`.
- Avoid `lwc:dom="manual"` and `innerHTML`. If you must inject HTML, sanitise it and document why.
- No `eval`, `new Function` or inline scripts. Third-party libraries load as static resources via `loadScript`/`loadStyle` and must be LWS-compatible.
- No hardcoded record IDs, org URLs or user IDs. Use `@salesforce/user/Id`, custom metadata or labels.
- Never store session IDs or tokens in component state; never log record data with personal information to the console.

## 7. Accessibility in LWC
- Base components handle most ARIA; supply `label` (use `variant="label-hidden"` only with another visible label nearby).
- Icons that convey meaning get `alternative-text`; decorative icons don't.
- Custom interactive elements need a real `<button>` or `role` + `tabindex="0"` + keyboard handlers. Prefer `<button>`.
- Move focus to the modal or new content when it opens and back to the trigger when it closes (`LightningModal` does this).
- Announce async results via toast or an element with `role="status"`.

## 8. Performance
- Use `cacheable=true` and LDS so data is shared across components.
- Use `lightning-datatable` with `enable-infinite-loading` or server-side pagination for large sets; never load unbounded records.
- Use `if:true`/`lwc:if` to avoid rendering hidden heavy subtrees; prefer `lwc:if` in new code.
- Debounce search inputs (300 ms is a sensible default) before calling Apex.

## 9. Testing with sfdx-lwc-jest
- Tests live in `__tests__/` and run with `npm run test:unit` (`sfdx-lwc-jest`).
- Wire adapters are test adapters in sfdx-lwc-jest: drive them with `getRecord.emit(mockData)` or `getRecord.error()`. For a wired Apex method, mock it with `createApexTestWireAdapter`.
- Mock Apex imports with `jest.mock('@salesforce/apex/Class.method', () => ({ default: jest.fn() }), { virtual: true })`.
- Clean up the DOM after each test (`while (document.body.firstChild) document.body.removeChild(document.body.firstChild)`).
- `await Promise.resolve()` (or a `flushPromises` helper) after changing state before asserting on the DOM.
- Run `sa11y` (`@sa11y/jest`) for automated accessibility checks where the project includes it.

## 10. Common pitfalls
| Pitfall | Fix |
|---|---|
| Reassigning an `@api` property inside the child | Copy it into a private field |
| Mutating `wire` data | Copy it first |
| `document.querySelector` returns null | Use `this.template.querySelector` |
| Render loop from setting state in `renderedCallback` | Guard with a flag or move to a getter |
| Event never reaches the grandparent | Re-dispatch from the parent or use LMS; avoid `composed: true` by default |
| Data stale after save | `refreshApex` or `notifyRecordUpdateAvailable` |
| Apex returns fields the user can't see | Enforce FLS in Apex with user mode |
