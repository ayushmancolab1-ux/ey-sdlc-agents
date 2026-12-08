> **REPLACE WITH HCL OFFICIAL**: industry-default content until HCL's official guidelines are supplied.

# Java and Spring Boot Standards Pack (`java-spring`)

Rules for Java 21 and Spring Boot 3.x services (Jakarta EE 10 namespace, Spring Framework 6). Apply together with `hcl-general` and `security-owasp`. Tooling defaults: Spotless with google-java-format or palantir-java-format for formatting, Checkstyle/PMD/SpotBugs or Error Prone for static checks, JUnit 5 with AssertJ for tests.

Cite rules by ID (for example `HCL-JAVA-005`). **Fix** says whether `fix` mode may apply the rule mechanically (`safe`) or must list it for a human (`manual`).

## Rule index

| ID | Rule | Severity | Category | Fix |
|---|---|---|---|---|
| HCL-JAVA-001 | Use constructor injection | error | structure | manual |
| HCL-JAVA-002 | Java naming conventions | error | naming | manual |
| HCL-JAVA-003 | Package by feature, not by layer | info | structure | manual |
| HCL-JAVA-004 | Use records for DTOs and value objects | warn | structure | manual |
| HCL-JAVA-005 | Never expose JPA entities from controllers | error | structure | manual |
| HCL-JAVA-006 | Bind config with `@ConfigurationProperties` | warn | structure | manual |
| HCL-JAVA-007 | Use the `jakarta.*` namespace | error | banned-pattern | safe |
| HCL-JAVA-008 | Validate request bodies with Bean Validation | error | error-handling | manual |
| HCL-JAVA-009 | Map errors centrally to `ProblemDetail` | warn | error-handling | manual |
| HCL-JAVA-010 | Close resources with try-with-resources | error | error-handling | manual |
| HCL-JAVA-011 | `Optional` is a return type only | warn | error-handling | manual |
| HCL-JAVA-012 | SLF4J placeholders, exception last | warn | logging | safe |
| HCL-JAVA-013 | Put correlation IDs in MDC | info | logging | manual |
| HCL-JAVA-014 | `@Transactional` on public service methods | error | structure | manual |
| HCL-JAVA-015 | Mark query transactions read-only | info | performance | manual |
| HCL-JAVA-016 | Use `java.time`, never `Date`/`Calendar` | warn | banned-pattern | manual |
| HCL-JAVA-017 | Money is `BigDecimal`, compared with `compareTo` | error | banned-pattern | manual |
| HCL-JAVA-018 | Prefer switch expressions and pattern matching | info | structure | manual |
| HCL-JAVA-019 | Return unmodifiable collections | info | structure | manual |
| HCL-JAVA-020 | Use `RestClient` with timeouts for HTTP calls | warn | performance | manual |
| HCL-JAVA-021 | Avoid N+1 queries | warn | performance | manual |
| HCL-JAVA-022 | Don't pin virtual threads | warn | performance | manual |
| HCL-JAVA-023 | Expose only required Actuator endpoints | error | security | manual |
| HCL-JAVA-024 | JUnit 5 + AssertJ with behaviour names | warn | testing | manual |
| HCL-JAVA-025 | Slice tests and Testcontainers, not H2 | info | testing | manual |

## Rules

### HCL-JAVA-001: Use constructor injection
- **Severity:** error · **Category:** structure
- **Rationale:** Field injection hides dependencies, prevents `final` fields and needs reflection in tests.

**Bad**
```java
@Service class OrderService { @Autowired private OrderRepository repo; }
```
**Good**
```java
@Service class OrderService {
  private final OrderRepository repo;
  OrderService(OrderRepository repo) { this.repo = repo; } // single constructor: no @Autowired needed
}
```

### HCL-JAVA-002: Java naming conventions
- **Severity:** error · **Category:** naming
- **Rationale:** Packages lowercase, types UpperCamelCase, members lowerCamelCase, constants UPPER_SNAKE_CASE.

**Bad**
```java
package com.hcl.Orders; class order_dto { static final int maxItems = 50; }
```
**Good**
```java
package com.hcl.orders; class OrderDto { static final int MAX_ITEMS = 50; }
```

### HCL-JAVA-003: Package by feature, not by layer
- **Severity:** info · **Category:** structure
- **Rationale:** Feature packages keep related code together and allow package-private visibility.

**Bad**
```text
controller/OrderController  service/OrderService  repository/OrderRepository
```
**Good**
```text
orders/OrderController  orders/OrderService  orders/OrderRepository  (package-private where possible)
```

### HCL-JAVA-004: Use records for DTOs and value objects
- **Severity:** warn · **Category:** structure
- **Rationale:** Records are immutable and give correct `equals`/`hashCode`/`toString` with no boilerplate.

**Bad**
```java
public class Address { private String city; /* getters, setters, equals, hashCode ... */ }
```
**Good**
```java
public record Address(String street, String city, String postcode) { }
```

### HCL-JAVA-005: Never expose JPA entities from controllers
- **Severity:** error · **Category:** structure
- **Rationale:** Entities leak schema, trigger lazy-loading during serialisation and enable mass assignment.

**Bad**
```java
@GetMapping("/{id}") Customer get(@PathVariable Long id) { return repo.findById(id).orElseThrow(); }
```
**Good**
```java
@GetMapping("/{id}") CustomerResponse get(@PathVariable Long id) { return mapper.toResponse(service.get(id)); }
```

### HCL-JAVA-006: Bind config with `@ConfigurationProperties`
- **Severity:** warn · **Category:** structure
- **Rationale:** Typed, validated config beats scattered `@Value` strings that fail at runtime.

**Bad**
```java
@Value("${payments.timeout}") int timeout; @Value("${payments.url}") String url;
```
**Good**
```java
@Validated @ConfigurationProperties("payments")
record PaymentProperties(@NotNull URI url, @NotNull Duration timeout) { }
```

### HCL-JAVA-007: Use the `jakarta.*` namespace
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** Spring Boot 3 is built on Jakarta EE 10; `javax.*` persistence and validation imports do not work.

**Bad**
```java
import javax.persistence.Entity; import javax.validation.constraints.NotNull;
```
**Good**
```java
import jakarta.persistence.Entity; import jakarta.validation.constraints.NotNull;
```

### HCL-JAVA-008: Validate request bodies with Bean Validation
- **Severity:** error · **Category:** error-handling
- **Rationale:** Declarative constraints reject bad input at the edge with a consistent 400 response.

**Bad**
```java
@PostMapping Order create(@RequestBody CreateOrder req) { ... }
```
**Good**
```java
record CreateOrder(@NotBlank String sku, @Positive int quantity) { }
@PostMapping Order create(@Valid @RequestBody CreateOrder req) { ... }
```

### HCL-JAVA-009: Map errors centrally to `ProblemDetail`
- **Severity:** warn · **Category:** error-handling
- **Rationale:** One `@RestControllerAdvice` gives every endpoint the same RFC 9457 error body.

**Bad**
```java
catch (NotFoundException e) { return ResponseEntity.status(404).body(e.getMessage()); } // in each controller
```
**Good**
```java
@RestControllerAdvice class ApiErrors {
  @ExceptionHandler ProblemDetail on(NotFoundException e) { return ProblemDetail.forStatusAndDetail(NOT_FOUND, e.getMessage()); }
}
```

### HCL-JAVA-010: Close resources with try-with-resources
- **Severity:** error · **Category:** error-handling
- **Rationale:** Manual `close()` leaks connections and streams when an exception is thrown first.

**Bad**
```java
InputStream in = Files.newInputStream(path); parse(in); in.close();
```
**Good**
```java
try (InputStream in = Files.newInputStream(path)) { parse(in); }
```

### HCL-JAVA-011: `Optional` is a return type only
- **Severity:** warn · **Category:** error-handling
- **Rationale:** `Optional` fields and parameters add nulls of their own; unchecked `get()` throws.

**Bad**
```java
void ship(Optional<Address> address) { send(address.get()); }
```
**Good**
```java
Optional<Address> findAddress(long id);
Address address = findAddress(id).orElseThrow(() -> new AddressNotFoundException(id));
```

### HCL-JAVA-012: SLF4J placeholders, exception last
- **Severity:** warn · **Category:** logging
- **Rationale:** Placeholders skip string building when the level is off; a trailing throwable keeps the stack trace.

**Bad**
```java
log.error("Payment failed for " + orderId + ": " + e.getMessage());
```
**Good**
```java
log.error("Payment failed for orderId={}", orderId, e);
```

### HCL-JAVA-013: Put correlation IDs in MDC
- **Severity:** info · **Category:** logging
- **Rationale:** A request-scoped ID in every line lets you trace one request across services.

**Bad**
```java
log.info("Processing request");
```
**Good**
```properties
# Micrometer Tracing puts traceId/spanId in MDC; add them to the log pattern
logging.pattern.level=%5p [${spring.application.name},%X{traceId:-},%X{spanId:-}]
```

### HCL-JAVA-014: `@Transactional` on public service methods
- **Severity:** error · **Category:** structure
- **Rationale:** Proxies ignore private methods and self-invocation, so the transaction silently never starts.

**Bad**
```java
public void checkout(Cart c) { this.saveAll(c); }
@Transactional private void saveAll(Cart c) { ... }
```
**Good**
```java
@Transactional public void checkout(Cart c) { orders.save(...); stock.reserve(...); }
```

### HCL-JAVA-015: Mark query transactions read-only
- **Severity:** info · **Category:** performance
- **Rationale:** `readOnly = true` skips dirty checking and lets the driver route to replicas.

**Bad**
```java
@Transactional public List<OrderView> history(long customerId) { ... }
```
**Good**
```java
@Transactional(readOnly = true) public List<OrderView> history(long customerId) { ... }
```

### HCL-JAVA-016: Use `java.time`, never `Date`/`Calendar`
- **Severity:** warn · **Category:** banned-pattern
- **Rationale:** Legacy date types are mutable and time-zone ambiguous; inject a `Clock` for testability.

**Bad**
```java
Date due = new Date(System.currentTimeMillis() + 86_400_000L);
```
**Good**
```java
Instant due = Instant.now(clock).plus(Duration.ofDays(1));
```

### HCL-JAVA-017: Money is `BigDecimal`, compared with `compareTo`
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** `double` loses cents; `BigDecimal.equals` treats `1.0` and `1.00` as different.

**Bad**
```java
double total = 0.1 + 0.2; if (price.equals(new BigDecimal(0.1))) { ... }
```
**Good**
```java
BigDecimal total = new BigDecimal("0.10").add(new BigDecimal("0.20"));
if (price.compareTo(new BigDecimal("0.10")) == 0) { ... }
```

### HCL-JAVA-018: Prefer switch expressions and pattern matching
- **Severity:** info · **Category:** structure
- **Rationale:** Java 21 switch patterns over sealed types are exhaustive and remove casts.

**Bad**
```java
if (p instanceof Card) { Card c = (Card) p; fee = c.fee(); } else if (p instanceof Bank) { ... }
```
**Good**
```java
BigDecimal fee = switch (payment) { case Card c -> c.fee(); case Bank b -> BigDecimal.ZERO; };
```

### HCL-JAVA-019: Return unmodifiable collections
- **Severity:** info · **Category:** structure
- **Rationale:** Callers cannot corrupt internal state through a returned list.

**Bad**
```java
public List<Line> lines() { return lines; }
```
**Good**
```java
public List<Line> lines() { return List.copyOf(lines); } // or stream.toList()
```

### HCL-JAVA-020: Use `RestClient` with timeouts for HTTP calls
- **Severity:** warn · **Category:** performance
- **Rationale:** `RestTemplate` is in maintenance mode; calls without timeouts exhaust threads when a dependency hangs.

**Bad**
```java
new RestTemplate().getForObject(url, Rate.class);
```
**Good**
```java
var factory = new JdkClientHttpRequestFactory(); factory.setReadTimeout(Duration.ofSeconds(3));
RestClient client = RestClient.builder().baseUrl(props.url().toString()).requestFactory(factory).build();
```

### HCL-JAVA-021: Avoid N+1 queries
- **Severity:** warn · **Category:** performance
- **Rationale:** Lazy collections touched in a loop issue one query per row.

**Bad**
```java
orders.findAll().forEach(o -> total += o.getLines().size());
```
**Good**
```java
@EntityGraph(attributePaths = "lines") List<Order> findByCustomerId(long customerId);
```

### HCL-JAVA-022: Don't pin virtual threads
- **Severity:** warn · **Category:** performance
- **Rationale:** On Java 21–23, blocking inside `synchronized` pins the carrier thread; use `ReentrantLock`.

**Bad**
```java
synchronized (this) { response = httpClient.send(request, ofString()); }
```
**Good**
```java
lock.lock(); try { response = httpClient.send(request, ofString()); } finally { lock.unlock(); }
```

### HCL-JAVA-023: Expose only required Actuator endpoints
- **Severity:** error · **Category:** security
- **Rationale:** `env`, `heapdump` and `configprops` leak secrets and internals.

**Bad**
```properties
management.endpoints.web.exposure.include=*
```
**Good**
```properties
management.endpoints.web.exposure.include=health,info,prometheus
```

### HCL-JAVA-024: JUnit 5 + AssertJ with behaviour names
- **Severity:** warn · **Category:** testing
- **Rationale:** Descriptive names and fluent assertions make failures self-explanatory.

**Bad**
```java
@Test void test1() { assertTrue(svc.price(cart) == 90); }
```
**Good**
```java
@Test void appliesTenPercentDiscountAboveThreshold() { assertThat(svc.price(cart)).isEqualByComparingTo("90.00"); }
```

### HCL-JAVA-025: Slice tests and Testcontainers, not H2
- **Severity:** info · **Category:** testing
- **Rationale:** H2 differs from the production database; `@ServiceConnection` wires a real one with no config.

**Bad**
```java
@SpringBootTest @AutoConfigureTestDatabase // H2 stands in for PostgreSQL
```
**Good**
```java
@DataJpaTest @Testcontainers @AutoConfigureTestDatabase(replace = Replace.NONE)
class OrderRepositoryTest { @Container @ServiceConnection static PostgreSQLContainer<?> db = new PostgreSQLContainer<>("postgres:16"); }
```
