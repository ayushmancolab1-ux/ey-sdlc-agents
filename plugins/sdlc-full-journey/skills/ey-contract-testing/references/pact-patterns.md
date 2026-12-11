# Pact and contract testing patterns

## Consumer test (pact-js, HTTP)

```typescript
import { PactV4, MatchersV3 } from '@pact-foundation/pact';
import { OrdersClient } from '../src/api/ordersClient';
const { like, eachLike, regex, datetime } = MatchersV3;

const provider = new PactV4({ consumer: 'web-app', provider: 'orders-api' });

describe('OrdersClient', () => {
  it('gets an order that exists', () =>
    provider
      .addInteraction()
      .given('order 42 exists')
      .uponReceiving('a request for order 42')
      .withRequest('GET', '/orders/42', (b) => b.headers({ Accept: 'application/json' }))
      .willRespondWith(200, (b) =>
        b.jsonBody({
          id: like('42'),
          status: regex('NEW|PAID|SHIPPED', 'NEW'),
          createdAt: datetime("yyyy-MM-dd'T'HH:mm:ssX", '2024-01-01T10:00:00Z'),
          lines: eachLike({ sku: like('TEST-1'), qty: like(1) }),
        }),
      )
      .executeTest(async (mock) => {
        const order = await new OrdersClient(mock.url).getOrder('42');  // real client code
        expect(order.status).toBe('NEW');
      }));

  it('handles a missing order', () =>
    provider
      .addInteraction()
      .given('order 999 does not exist')
      .uponReceiving('a request for a missing order')
      .withRequest('GET', '/orders/999')
      .willRespondWith(404)
      .executeTest(async (mock) => {
        await expect(new OrdersClient(mock.url).getOrder('999')).rejects.toThrow('not found');
      }));
});
```

## Provider verification (pact-jvm, JUnit 5, Spring)

```java
@Provider("orders-api")
@PactBroker  // URL and token from PACT_BROKER_BASE_URL / PACT_BROKER_TOKEN
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class OrdersProviderPactTest {
  @LocalServerPort int port;
  @Autowired OrderRepository orders;

  @BeforeEach void target(PactVerificationContext ctx) { ctx.setTarget(new HttpTestTarget("localhost", port)); }

  @TestTemplate @ExtendWith(PactVerificationInvocationContextProvider.class)
  void verify(PactVerificationContext ctx) { ctx.verifyInteraction(); }

  @State("order 42 exists")
  void order42() { orders.save(new Order("42", "CUST-TEST", new BigDecimal("10.00"), "NEW")); }

  @State("order 999 does not exist")
  void noOrder() { orders.deleteById("999"); }
}
```

Use `@PactBrokerConsumerVersionSelectors` to verify `mainBranch`, `deployedOrReleased` and, for pending pacts, `matchingBranch`. Enable `pactbroker.enablePending=true` so a new consumer expectation doesn't break the provider build before it's implemented.

## Message pact (event)
- Consumer: `MessageConsumerPact` (JS) or `@PactTestFor(providerType = ASYNCH)` (JVM). Describe the message with matchers, then pass it to the real handler function.
- Provider: map each message description to a function that builds the message with the real publisher code (`@PactVerifyProvider("an OrderPlaced event")`).

## Other contract styles

| Situation | Approach |
|---|---|
| Provider can't run Pact verification | Bi-directional: consumer publishes pacts; provider publishes its OpenAPI plus proof it was tested; PactFlow compares them |
| Many event consumers, schema registry exists | Registry compatibility mode `BACKWARD` (or `FULL`) enforced in CI; consumer tests deserialise sample messages against the registered schema |
| AsyncAPI-described events | Validate produced messages against the AsyncAPI payload schema in the producer's tests |
| GraphQL | Consumer operations (`.graphql` files) validated against the provider schema in CI (`graphql-inspector validate`); schema changes diffed for breaking changes; Pact also supports GraphQL interactions over HTTP |

## Matcher rules
- Match on type for IDs, amounts and text (`like`), on pattern for enums and formats (`regex`), and use `eachLike` for arrays with a minimum length.
- Use literal values only where the consumer branches on the exact value.
- Never include fields the consumer doesn't read.

## CI wiring

Consumer pipeline:
1. Run consumer tests → pact files in `pacts/`.
2. `pact-broker publish pacts --consumer-app-version $GIT_SHA --branch $GIT_BRANCH`
3. Before deploy: `pact-broker can-i-deploy --pacticipant web-app --version $GIT_SHA --to-environment <env>`
4. After deploy: `pact-broker record-deployment --pacticipant web-app --version $GIT_SHA --environment <env>`

Provider pipeline:
1. Verify pacts from the broker on every build, publishing results with `--provider-app-version $GIT_SHA --provider-version-branch $GIT_BRANCH`.
2. A broker webhook on `contract_requiring_verification_published` triggers a verification build for the changed pact only.
3. `can-i-deploy` before deploy and `record-deployment` after, as above.

`PACT_BROKER_BASE_URL` and `PACT_BROKER_TOKEN` are CI secrets. Never commit them.

## Common mistakes
- Testing a hand-written HTTP call instead of the consumer's client class.
- Provider states that call other services or rely on shared environment data.
- Contracts copied from the provider's full response, so every provider change breaks them.
- Verifying only against the latest pact instead of deployed and released versions.
