# Test patterns by framework

The same rules apply in every framework. Only the syntax changes.

| Rule | Why |
|---|---|
| Arrange, Act, Assert, in that order, with a blank line between | A reader sees the setup, the one action and the expectation at a glance |
| One behaviour per test | A failure names exactly one broken behaviour |
| Name = scenario + expected outcome | The test report reads as a specification |
| Assert outputs, state or interactions | Assertion-free tests pass on broken code |
| Mock only at boundaries | Over-mocking tests the mocks, not the code |
| Tag with the story ID | `ey-traceability-matrix` links tests to requirements |
| Deterministic: fixed clock, seeds and data | Flaky tests get ignored, then deleted |

**Naming patterns** (pick the one the repository already uses):
- `methodName_condition_expectedResult` → `applyDiscount_orderBelowThreshold_returnsFullPrice`
- `should <outcome> when <condition>` → `"should return full price when order is below threshold"`
- `test_<unit>_<condition>_<outcome>` → `test_apply_discount_below_threshold_returns_full_price`

**What counts as a boundary to mock:** HTTP clients, message brokers, the system clock, random number generators, the file system, email or SMS gateways, payment and other third-party SDKs, and other services. **What not to mock:** the class under test, value objects, simple data structures, and the database in an integration test (use an in-memory or containerised instance instead).

---

## JUnit 5 (Java, Spring Boot)

```java
@Tag("STORY-12")
class DiscountServiceTest {

    private final Clock clock = Clock.fixed(Instant.parse("2025-01-15T10:00:00Z"), ZoneOffset.UTC);
    private final RateClient rateClient = mock(RateClient.class);          // boundary: remote service
    private final DiscountService service = new DiscountService(rateClient, clock);

    @Test
    void applyDiscount_orderAtThreshold_appliesTenPercent() {
        // Arrange
        when(rateClient.currentRate("GOLD")).thenReturn(new BigDecimal("0.10"));
        Order order = new Order("GOLD", new BigDecimal("100.00"));

        // Act
        BigDecimal total = service.applyDiscount(order);

        // Assert
        assertThat(total).isEqualByComparingTo("90.00");
    }

    @ParameterizedTest(name = "amount {0} → total {1}")
    @CsvSource({"99.99, 99.99", "100.00, 90.00", "100.01, 90.01"})   // boundary values around 100
    void applyDiscount_boundaries(String amount, String expected) {
        when(rateClient.currentRate("GOLD")).thenReturn(new BigDecimal("0.10"));
        assertThat(service.applyDiscount(new Order("GOLD", new BigDecimal(amount))))
            .isEqualByComparingTo(expected);
    }

    @Test
    void applyDiscount_nullOrder_throwsIllegalArgument() {
        assertThatThrownBy(() -> service.applyDiscount(null))
            .isInstanceOf(IllegalArgumentException.class)
            .hasMessageContaining("order");
    }
}
```

- Use AssertJ (`assertThat`) if present, else JUnit `Assertions`. Use `assertThrows` / `assertThatThrownBy`, never `try { … fail(); } catch`.
- `@Tag("STORY-12")` on the class or method. Several tags are allowed. Run them with `mvn test -Dgroups=STORY-12`.
- Spring: prefer plain unit tests. Use `@WebMvcTest` for controllers (with `@MockBean` for the service), `@DataJpaTest` for repositories, and `@SpringBootTest` + Testcontainers only for true integration tests.
- Money: `BigDecimal` with `isEqualByComparingTo`, never `double`.
- Name integration tests `*IT.java` so Failsafe runs them separately from Surefire unit tests.

## pytest (Python)

```python
import pytest
from decimal import Decimal

pytestmark = pytest.mark.story("STORY-12")   # register "story" in pytest.ini markers

@pytest.fixture
def service(mocker):
    rate_client = mocker.Mock()               # boundary: remote service
    rate_client.current_rate.return_value = Decimal("0.10")
    return DiscountService(rate_client=rate_client, clock=lambda: FIXED_NOW)

@pytest.mark.parametrize(
    "amount, expected",
    [("99.99", "99.99"), ("100.00", "90.00"), ("100.01", "90.01")],
    ids=["below-threshold", "at-threshold", "above-threshold"],
)
def test_apply_discount_boundaries(service, amount, expected):
    total = service.apply_discount(Order("GOLD", Decimal(amount)))

    assert total == Decimal(expected)

def test_apply_discount_unknown_tier_raises(service):
    with pytest.raises(ValueError, match="unknown tier"):
        service.apply_discount(Order("PLATINUM-X", Decimal("10")))
```

- Register markers in `pytest.ini` / `pyproject.toml` (`markers = ["story(id): links a test to a story"]`) so `--strict-markers` doesn't fail.
- Use fixtures for setup and `tmp_path` for files. `monkeypatch` for environment variables. `freezegun` or an injected clock for time.
- Mock where the name is *looked up* (`mocker.patch("app.orders.http_get")`), not where it is defined.
- Django: `@pytest.mark.django_db`. FastAPI: `TestClient` with dependency overrides for boundaries.

## Jest and Vitest (JavaScript, TypeScript, React)

```ts
// STORY-12
import { describe, it, expect, vi, beforeEach } from 'vitest';   // Jest: globals, jest.fn()

describe('applyDiscount [STORY-12]', () => {
  const rateClient = { currentRate: vi.fn() };                     // boundary: remote service

  beforeEach(() => {
    vi.resetAllMocks();
    rateClient.currentRate.mockResolvedValue(0.1);
  });

  it.each([
    [99.99, 99.99],
    [100, 90],
    [100.01, 90.01],
  ])('returns %d → %d around the 100 threshold', async (amount, expected) => {
    const total = await applyDiscount({ tier: 'GOLD', amount }, rateClient);

    expect(total).toBeCloseTo(expected, 2);
  });

  it('rejects when the rate service is unavailable', async () => {
    rateClient.currentRate.mockRejectedValue(new Error('timeout'));

    await expect(applyDiscount({ tier: 'GOLD', amount: 100 }, rateClient))
      .rejects.toThrow('timeout');
  });
});
```

- Put the story ID in the `describe` title (`[STORY-12]`) *and* a `// STORY-12` comment; `--testNamePattern STORY-12` then selects them.
- Always `await` async assertions (`await expect(...).rejects`). A missing `await` makes the test pass vacuously.
- Fake timers (`vi.useFakeTimers()` / `jest.useFakeTimers()`) instead of real waits. Reset mocks between tests.
- React: Testing Library. Query by role and accessible name (`getByRole('button', { name: /save/i })`), drive with `userEvent`, and assert what the user sees. Don't assert on internal state or snapshot whole trees.
- Mock HTTP with MSW (or the project's existing fetch mock) at the network boundary, not by mocking your own hooks.

## NUnit and xUnit (.NET)

```csharp
// xUnit
[Trait("Story", "STORY-12")]
public class DiscountServiceTests
{
    private readonly Mock<IRateClient> _rateClient = new();               // boundary
    private readonly DiscountService _sut;

    public DiscountServiceTests()
    {
        _rateClient.Setup(c => c.CurrentRateAsync("GOLD")).ReturnsAsync(0.10m);
        _sut = new DiscountService(_rateClient.Object, new FakeTimeProvider());
    }

    [Theory]
    [InlineData(99.99, 99.99)]
    [InlineData(100.00, 90.00)]
    [InlineData(100.01, 90.01)]
    public async Task ApplyDiscount_AroundThreshold_ReturnsExpectedTotal(decimal amount, decimal expected)
    {
        var total = await _sut.ApplyDiscountAsync(new Order("GOLD", amount));

        Assert.Equal(expected, total);
    }
}

// NUnit equivalent
[TestFixture, Category("STORY-12")]
public class DiscountServiceNUnitTests
{
    [TestCase(100.00, 90.00)]
    public async Task ApplyDiscount_AtThreshold_AppliesTenPercent(decimal amount, decimal expected) { /* … */ }
}
```

- Story tags: xUnit `[Trait("Story", "STORY-12")]` (filter `--filter Story=STORY-12`); NUnit `[Category("STORY-12")]` (filter `--filter TestCategory=STORY-12`).
- `async Task`, never `async void`. Use `Assert.ThrowsAsync<T>` for exceptions.
- ASP.NET Core integration: `WebApplicationFactory<Program>` with test services replacing boundaries. EF Core: SQLite in-memory or Testcontainers, not the `InMemory` provider for relational behaviour.

## Playwright (end-to-end, functional)

```ts
import { test, expect } from '@playwright/test';

test.describe('Checkout discount @STORY-12', () => {
  test('gold customer sees 10% off at the threshold', { tag: '@STORY-12' }, async ({ page }) => {
    // Arrange
    await page.route('**/api/rates/GOLD', r => r.fulfill({ json: { rate: 0.1 } }));   // stub external dependency
    await page.goto('/checkout?fixture=gold-100');

    // Act
    await page.getByRole('button', { name: 'Apply discount' }).click();

    // Assert
    await expect(page.getByTestId('order-total')).toHaveText('£90.00');
  });
});
```

- Locate by role, label or `data-testid`, never by CSS chains or XPath tied to layout.
- Use web-first assertions (`await expect(locator).toHaveText(...)`). They retry. Never `waitForTimeout`.
- Seed data through an API or fixture, not through the UI of another feature. Each test creates what it needs.
- Keep end-to-end tests to the critical journeys. Push detail down to unit tests.
- Use `storageState` for login instead of logging in through the UI in every test. Never commit real credentials.

## Gherkin (functional specifications)

```gherkin
@STORY-12
Feature: Loyalty discount at checkout

  Scenario Outline: Discount applies from the threshold upwards
    Given a GOLD customer with a basket worth <amount>
    When they view the order total
    Then the total is <total>

    Examples:
      | amount | total |
      | 99.99  | 99.99 |
      | 100.00 | 90.00 |
```

- One acceptance criterion per scenario. Declarative steps (what, not how: "Given a GOLD customer", not "click the tier dropdown").
- Tag the feature or scenario with the story ID.

## Apex (Salesforce)

```apex
@IsTest
private class DiscountServiceTest {
    // STORY-12

    @TestSetup
    static void makeData() {
        Account acc = TestDataFactory.createAccount('GOLD');
        insert acc;
    }

    @IsTest
    static void applyDiscount_atThreshold_appliesTenPercent() {
        Account acc = [SELECT Id FROM Account LIMIT 1];
        Opportunity opp = TestDataFactory.buildOpportunity(acc.Id, 100.00);

        Test.startTest();
        insert opp;                                           // trigger runs inside fresh limits
        Test.stopTest();

        Opportunity result = [SELECT Amount_After_Discount__c FROM Opportunity WHERE Id = :opp.Id];
        Assert.areEqual(90.00, result.Amount_After_Discount__c, 'GOLD at threshold gets 10% off');
    }

    @IsTest
    static void applyDiscount_bulk200_staysWithinLimits() {
        Account acc = [SELECT Id FROM Account LIMIT 1];
        List<Opportunity> opps = new List<Opportunity>();
        for (Integer i = 0; i < 200; i++) {
            opps.add(TestDataFactory.buildOpportunity(acc.Id, 100.00));
        }

        Test.startTest();
        insert opps;
        Test.stopTest();

        Assert.areEqual(200, [SELECT COUNT() FROM Opportunity WHERE Amount_After_Discount__c = 90.00]);
    }

    @IsTest
    static void applyDiscount_userWithoutFieldAccess_isDenied() {
        User restricted = TestDataFactory.createStandardUser();
        System.runAs(restricted) {
            Test.startTest();
            try {
                DiscountService.applyDiscount(new List<Id>());
                Assert.fail('Expected a security exception');
            } catch (System.SecurityException e) {
                Assert.isTrue(e.getMessage().contains('Amount_After_Discount__c'));
            }
            Test.stopTest();
        }
    }
}
```

- `@IsTest` classes are `private`. Never `@IsTest(SeeAllData=true)`: create every record the test needs.
- `Test.startTest()` / `Test.stopTest()` around exactly the action under test. It resets governor limits and forces async work (future, queueable, batch) to complete before the asserts.
- Every trigger and batch class gets a **200-record bulk test**, because triggers receive records in chunks of 200.
- Use `Assert.areEqual` / `Assert.isTrue` (or `System.assertEquals`) with a message. A test that only reaches coverage without asserting fails the review.
- Callouts: `Test.setMock(HttpCalloutMock.class, new MockRateService())`. Platform events: `Test.getEventBus().deliver()`.
- Positive, negative (validation errors, `DmlException`) and permission (`System.runAs`) cases for every public method.
- No hardcoded record IDs. Query them or use the IDs of records created in the test.
- Aim for 85%+ per class even though 75% org-wide is the deploy minimum, and cover the branches, not just the lines.

## Lightning Web Components (Jest)

```js
// STORY-12
import { createElement } from 'lwc';
import DiscountPanel from 'c/discountPanel';
import getRate from '@salesforce/apex/DiscountController.getRate';

jest.mock('@salesforce/apex/DiscountController.getRate', () => ({ default: jest.fn() }), { virtual: true });

afterEach(() => { while (document.body.firstChild) document.body.removeChild(document.body.firstChild); jest.clearAllMocks(); });

it('shows the discounted total [STORY-12]', async () => {
  getRate.mockResolvedValue(0.1);
  const el = createElement('c-discount-panel', { is: DiscountPanel });
  el.amount = 100;
  document.body.appendChild(el);

  await Promise.resolve(); await Promise.resolve();   // flush the Apex promise and re-render

  expect(el.shadowRoot.querySelector('[data-id="total"]').textContent).toBe('90.00');
});
```

## Red flags to fix before handing over
- A test that passes when the production line it targets is deleted (mutate it mentally: would the assertion catch it?).
- Assertions on `toString()` output, log lines or private fields.
- Shared mutable fixtures modified by several tests.
- `@Disabled`, `skip`, `xit` or `@Ignore` added without a linked ticket.
- Real dates (`now()`), random values or network calls without a seam.
