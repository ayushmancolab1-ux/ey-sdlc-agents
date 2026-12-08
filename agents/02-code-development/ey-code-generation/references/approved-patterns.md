> **REPLACE WITH HCL OFFICIAL**: industry-default content until HCL's official guidelines are supplied.

# Approved implementation patterns

These are the defaults this skill follows when the project profile and the repository don't say otherwise. Precedence is: project rules in `.ey-agents/standards/` → standards packs from the profile → the repository's existing conventions → this file.

## 1. Cross-stack principles

### Layering
- **Presentation / entry point** (controller, handler, CLI, trigger, scheduled job): parses input, calls one application service, maps the result. No business rules here.
- **Application / service**: orchestrates a use case, owns the transaction boundary, enforces authorisation decisions that depend on business data.
- **Domain**: entities, value objects and pure business rules. No framework, I/O or logging imports where the stack allows it.
- **Infrastructure / adapters**: repositories, HTTP clients, message producers, file and cache access. Implement interfaces declared by the inner layers.
- Dependencies point inward only. A domain class never imports a repository implementation or an HTTP client.
- One use case per service method. Name methods after the business action (`approveCreditLimit`), not the CRUD operation (`updateRecord`).

### Dependency injection
- Inject collaborators through the constructor. Avoid field injection, service locators and static singletons, because they hide dependencies and make tests depend on global state.
- Depend on interfaces at layer boundaries (repositories, gateways, clocks). Don't create interfaces for classes with one implementation and no boundary to cross.
- Inject time (`Clock`, `TimeProvider`, a `now()` function) and randomness/ID generation so tests are deterministic.

### Error handling
- Validate input at the boundary and fail fast with a specific error. Inside the domain, assume valid input and use types (value objects, enums) to keep it valid.
- Use a small, explicit set of application errors: `ValidationError`, `NotFound`, `Conflict`, `Forbidden`, `DependencyFailure`. Map them to transport codes in one place at the edge (see ey-api-development for HTTP).
- Never swallow an exception. Either handle it (recover, retry, compensate) or add context and rethrow. Preserve the cause.
- Don't use exceptions for ordinary control flow in hot paths; return a result type or `Optional`/nullable where the stack idiom prefers it.
- Release resources deterministically (`try-with-resources`, `using`, `with`, `finally`).
- User-facing messages never contain stack traces, SQL, internal IDs or secrets.

### Logging
- Structured logs (key/value or JSON) with a correlation or trace ID on every line in a request or job.
- Levels: `ERROR` = needs a human; `WARN` = degraded but handled; `INFO` = business events and lifecycle (one or two per use case); `DEBUG` = diagnostics, off in production.
- Log an exception once, at the place that handles it. Don't log-and-rethrow at every layer.
- Never log secrets, tokens, passwords, full card numbers, national IDs or full request bodies with personal data. Mask or omit them.
- Use parameterised log messages (`log.info("Order {} approved", id)`), not string concatenation.

### Configuration
- All environment-specific values come from configuration: environment variables, the framework's config files, or a secrets manager for credentials.
- Bind configuration to a typed object and validate it at startup, so a missing value fails the deploy rather than the first request.
- Provide safe defaults only for non-sensitive tuning values (timeouts, page sizes). No default passwords, keys or URLs to real environments.
- Feature flags are configuration too: read them through one abstraction and remove them when the feature is fully released.

### Code shape
- Functions do one thing; aim for under ~30 lines and cyclomatic complexity under 10.
- Prefer immutable data and pure functions for business rules; they are trivial to test.
- Money uses a decimal type with an explicit currency, never floating point. Time is stored in UTC and converted at the edge.
- No dead code, commented-out code or speculative extension points.

## 2. Java / Spring Boot
- Package by feature (`com.example.orders.{api,application,domain,infrastructure}`), not by technical layer across the whole app.
- Constructor injection with `final` fields; one constructor means no `@Autowired` is needed. Lombok `@RequiredArgsConstructor` is acceptable if the repo already uses Lombok.
- `@Service` classes own `@Transactional` boundaries; keep transactions off controllers and repositories. Use `readOnly = true` for queries.
- Typed config with `@ConfigurationProperties` + `@Validated` records. Secrets come from the environment or a vault integration, never `application.yml` in the repo.
- Errors: domain exceptions extend a base `ApplicationException`; one `@RestControllerAdvice` maps them (for HTTP detail see ey-api-development).
- Logging: SLF4J with MDC for `traceId`; Micrometer Tracing if present.
- Use `Optional` for absent return values, never for fields or parameters. Use `java.time` and `BigDecimal`.
- Tests: JUnit 5 + AssertJ + Mockito; `@DataJpaTest` / Testcontainers for repositories; avoid `@SpringBootTest` for pure unit tests.

```java
@Service
@RequiredArgsConstructor
class CreditLimitService {
    private final CustomerRepository customers;
    private final Clock clock;

    @Transactional
    public CreditDecision approve(CustomerId id, Money requested) {
        Customer customer = customers.findById(id)
            .orElseThrow(() -> new NotFoundException("customer", id));
        CreditDecision decision = customer.requestLimit(requested, Instant.now(clock));
        customers.save(customer);
        return decision;
    }
}
```

## 3. .NET (C#)
- Projects by layer: `App.Api`, `App.Application`, `App.Domain`, `App.Infrastructure`; tests mirror them.
- Built-in DI (`IServiceCollection`) with constructor injection. Register lifetimes deliberately: `Scoped` for `DbContext` and per-request services, `Singleton` only for stateless, thread-safe services.
- Options pattern: `services.AddOptions<PaymentOptions>().BindConfiguration("Payment").ValidateDataAnnotations().ValidateOnStart()`. Secrets via user-secrets locally and Key Vault or environment in deployed environments.
- `async`/`await` all the way down; pass `CancellationToken`; never `.Result` or `.Wait()`.
- Nullable reference types enabled; treat warnings as errors where the repo does.
- Errors: domain exceptions or a `Result<T>` type, mapped once by middleware or `IExceptionHandler` to ProblemDetails.
- Logging: `ILogger<T>` with message templates and scopes for correlation; source-generated `LoggerMessage` on hot paths.
- Use `decimal` for money, `DateTimeOffset` or `TimeProvider` for time.
- Tests: xUnit or NUnit (match the repo) + FluentAssertions if present + NSubstitute or Moq.

## 4. Node.js / TypeScript
- `strict: true` in `tsconfig`. No `any` in new code; use `unknown` and narrow.
- Structure by feature module (`src/orders/{order.service.ts,order.repository.ts,order.types.ts}`).
- DI: constructor injection via the framework (NestJS providers) or plain factory functions that take dependencies as parameters. Avoid importing singletons with side effects at module load.
- Validate external input with a schema library already in the repo (zod, class-validator, joi) at the boundary; derive types from the schema.
- Errors: subclasses of a base `AppError` with a `code`; never throw strings. Always `await` or return promises; handle rejections.
- Config: read `process.env` in one `config.ts`, validate it at startup, export a frozen typed object.
- Logging: pino or the framework logger, JSON in production, with a request ID via AsyncLocalStorage or framework context.
- Tests: Jest or Vitest (match the repo); fake timers for time; no real network in unit tests.

```ts
export function createInvoiceService(deps: { invoices: InvoiceRepo; clock: () => Date }) {
  return {
    async issue(cmd: IssueInvoice): Promise<Invoice> {
      const draft = await deps.invoices.findDraft(cmd.invoiceId);
      if (!draft) throw new NotFoundError('invoice', cmd.invoiceId);
      const issued = issueInvoice(draft, deps.clock());
      await deps.invoices.save(issued);
      return issued;
    },
  };
}
```

## 5. Python
- Python 3.10+; type hints on all public functions; `mypy` or `pyright` clean where the repo runs one.
- Package layout `src/<pkg>/<feature>/{service.py,repository.py,models.py}`.
- DI: pass collaborators to `__init__` or as function parameters; FastAPI `Depends` at the edge only. Don't import global clients inside business functions.
- Data: `dataclasses` (frozen where possible) or pydantic models at boundaries. `Decimal` for money, timezone-aware `datetime` in UTC.
- Errors: a small hierarchy rooted at `AppError`; never bare `except:`; use `raise ... from err` to keep the cause.
- Config: `pydantic-settings` or a single `settings.py` reading `os.environ`, validated at import of the app entry point, not in library code.
- Logging: `logging.getLogger(__name__)`; structured output via the repo's formatter; lazy `%s` formatting.
- Tests: pytest with fixtures; `freezegun` or an injected clock; `pytest.mark.parametrize` for edge cases.

## 6. Salesforce Apex
- Layers: trigger → trigger handler → service → selector (SOQL) and domain classes. One trigger per object, no logic in the trigger body.
- Bulkify everything: methods take collections; no SOQL or DML inside loops; collect IDs, query once into a `Map<Id, SObject>`.
- Sharing: declare `with sharing` by default; `inherited sharing` for utilities; `without sharing` only with a comment explaining why.
- Enforce CRUD/FLS: `WITH USER_MODE` in SOQL and `Database.insert(records, AccessLevel.USER_MODE)` for DML (or `Security.stripInaccessible` on older API versions).
- No hardcoded record IDs, profile names or org URLs. Use Custom Metadata Types or Custom Settings for configuration and Named Credentials for endpoints.
- Errors: custom exceptions extending `Exception`; use `addError` on records in trigger context so users see a clean message; catch only what you can handle.
- Async: Queueable for chained work and callouts, Batch for large volumes, `@future` only for simple legacy cases. Check limits with `Limits` methods in loops over large data.
- Tests: `@IsTest` classes with a `@TestSetup` factory, `Test.startTest()/stopTest()`, bulk tests with 200 records, assertions with messages, never `SeeAllData=true`.

```apex
public with sharing class OpportunityService {
    public static void applyDiscountPolicy(List<Opportunity> opps) {
        Set<Id> accountIds = new Set<Id>();
        for (Opportunity o : opps) { accountIds.add(o.AccountId); }
        Map<Id, Account> accounts = new Map<Id, Account>(
            [SELECT Id, Tier__c FROM Account WHERE Id IN :accountIds WITH USER_MODE]
        );
        for (Opportunity o : opps) {
            o.Discount__c = DiscountPolicy.forTier(accounts.get(o.AccountId)?.Tier__c);
        }
    }
}
```

## 7. When the repo disagrees with this file
Follow the repository, mention the difference in the change summary, and don't mix two styles in one module. If the existing pattern is unsafe (for example, secrets in config files or SQL built by concatenation), don't copy it: use the safe pattern and flag the existing code as a follow-up.
