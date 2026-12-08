# Component test template

Copy the section for your framework into the test file next to the component. Keep the same shape in every component test: **render → states → interaction → accessibility**. Tag each test with the story ID so traceability tools can find it.

What every component test file covers:
1. Renders the success state with realistic data.
2. Renders the loading, empty and error states.
3. Handles the main user interaction and emits the right event or calls the right callback.
4. Validates input and shows the error message next to the field.
5. Passes an automated accessibility check (where the tooling is installed).

Query by role, label and visible text, in that order of preference. Mock the network or data layer at the boundary, never the component under test.

## React (Jest or Vitest + React Testing Library)

```tsx
// CustomerForm.test.tsx  STORY-21
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axe } from 'jest-axe'; // optional: only if jest-axe is installed
import { CustomerForm } from './CustomerForm';

const customer = { id: 'c-1', name: 'Sample Customer', email: 'sample@example.com' };

describe('CustomerForm', () => {
  it('shows the customer details for editing', () => {
    render(<CustomerForm customer={customer} onSave={jest.fn()} />);
    expect(screen.getByLabelText(/name/i)).toHaveValue('Sample Customer');
    expect(screen.getByLabelText(/email/i)).toHaveValue('sample@example.com');
  });

  it('shows a loading indicator while saving and blocks a second submit', async () => {
    const onSave = jest.fn(() => new Promise<void>(() => {})); // never resolves
    render(<CustomerForm customer={customer} onSave={onSave} />);
    await userEvent.click(screen.getByRole('button', { name: /save/i }));
    expect(screen.getByRole('button', { name: /saving/i })).toBeDisabled();
    expect(onSave).toHaveBeenCalledTimes(1);
  });

  it('rejects an invalid email and explains how to fix it', async () => {
    const onSave = jest.fn();
    render(<CustomerForm customer={customer} onSave={onSave} />);
    const email = screen.getByLabelText(/email/i);
    await userEvent.clear(email);
    await userEvent.type(email, 'not-an-email');
    await userEvent.click(screen.getByRole('button', { name: /save/i }));
    expect(email).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByText(/enter an email address like/i)).toBeInTheDocument();
    expect(onSave).not.toHaveBeenCalled();
  });

  it('announces a save failure', async () => {
    const onSave = jest.fn().mockRejectedValue(new Error('500'));
    render(<CustomerForm customer={customer} onSave={onSave} />);
    await userEvent.click(screen.getByRole('button', { name: /save/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not save/i);
  });

  it('has no detectable accessibility violations', async () => {
    const { container } = render(<CustomerForm customer={customer} onSave={jest.fn()} />);
    expect(await axe(container)).toHaveNoViolations();
  });
});
```
With Vitest, replace `jest.fn()` with `vi.fn()` and import `vi` from `vitest`.

## Angular (TestBed + Jasmine/Karma or Jest)

```ts
// customer-list.component.spec.ts  STORY-22
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { of, throwError } from 'rxjs';
import { CustomerListComponent } from './customer-list.component';
import { CustomerService } from './customer.service';

describe('CustomerListComponent', () => {
  let fixture: ComponentFixture<CustomerListComponent>;
  let service: jasmine.SpyObj<CustomerService>;

  async function setup(result: ReturnType<CustomerService['list']>) {
    service = jasmine.createSpyObj<CustomerService>('CustomerService', ['list']);
    service.list.and.returnValue(result);
    await TestBed.configureTestingModule({
      imports: [CustomerListComponent],          // standalone component
      providers: [{ provide: CustomerService, useValue: service }],
    }).compileComponents();
    fixture = TestBed.createComponent(CustomerListComponent);
    fixture.detectChanges();
  }

  const text = () => fixture.nativeElement.textContent as string;

  it('lists customers', async () => {
    await setup(of([{ id: 'c-1', name: 'Sample Customer' }]));
    expect(text()).toContain('Sample Customer');
  });

  it('shows an empty state when there are no customers', async () => {
    await setup(of([]));
    expect(text()).toContain('No customers yet');
  });

  it('shows an error with a retry button', async () => {
    await setup(throwError(() => new Error('500')));
    const alert = fixture.debugElement.query(By.css('[role="alert"]'));
    expect(alert.nativeElement.textContent).toContain('could not load');
    expect(fixture.debugElement.query(By.css('button')).nativeElement.textContent).toContain('Retry');
  });

  it('emits the selected customer', async () => {
    await setup(of([{ id: 'c-1', name: 'Sample Customer' }]));
    const emitted: string[] = [];
    fixture.componentInstance.selected.subscribe((id: string) => emitted.push(id));
    fixture.debugElement.query(By.css('button[aria-label^="Open"]')).nativeElement.click();
    expect(emitted).toEqual(['c-1']);
  });
});
```
With Jest, use `jest.fn()` mocks instead of `jasmine.createSpyObj`. If `@testing-library/angular` is installed, prefer its `render` and `screen` queries by role and label.

## Lightning Web Components (sfdx-lwc-jest)

```js
// force-app/main/default/lwc/accountTierBadge/__tests__/accountTierBadge.test.js  STORY-23
import { createElement } from 'lwc';
import AccountTierBadge from 'c/accountTierBadge';
import { getRecord } from 'lightning/uiRecordApi';

const mockAccount = { fields: { Tier__c: { value: 'Gold' } } };
const flushPromises = () => Promise.resolve();

describe('c-account-tier-badge', () => {
  afterEach(() => {
    while (document.body.firstChild) {
      document.body.removeChild(document.body.firstChild);
    }
    jest.clearAllMocks();
  });

  function mount() {
    const element = createElement('c-account-tier-badge', { is: AccountTierBadge });
    element.recordId = '001000000000000AAA'; // shortcut: fixture ID only, never a real org record
    document.body.appendChild(element);
    return element;
  }

  it('shows a spinner while loading', () => {
    const element = mount();
    expect(element.shadowRoot.querySelector('lightning-spinner')).not.toBeNull();
  });

  it('shows the tier when the record loads', async () => {
    const element = mount();
    getRecord.emit(mockAccount);
    await flushPromises();
    expect(element.shadowRoot.textContent).toContain('Gold');
  });

  it('shows an error message when the record fails to load', async () => {
    const element = mount();
    getRecord.error();
    await flushPromises();
    expect(element.shadowRoot.querySelector('[role="alert"]')).not.toBeNull();
  });

  it('is accessible', async () => {
    const element = mount();
    getRecord.emit(mockAccount);
    await flushPromises();
    await expect(element).toBeAccessible(); // requires @sa11y/jest setup
  });
});
```
Mock imperative Apex with `jest.mock('@salesforce/apex/AccountController.getTier', () => ({ default: jest.fn() }), { virtual: true })` and set `mockResolvedValue` / `mockRejectedValue` per test.

## Checklist for the finished test file
- [ ] One test per state (success, loading, empty, error) and per main interaction.
- [ ] Assertions check what the user sees or what the component emits, not internal state.
- [ ] No real network calls, timers or dates; mocks are reset between tests.
- [ ] Story ID appears in the file header or test names.
