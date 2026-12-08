> **REPLACE WITH HCL OFFICIAL**: industry-default content until HCL's official guidelines are supplied.

# .NET and C# Standards Pack (`dotnet`)

Rules for .NET 8 (LTS) and C# 12: ASP.NET Core, EF Core 8 and class libraries. Apply together with `hcl-general` and `security-owasp`. Tooling defaults: `.editorconfig` with `dotnet format`, the built-in .NET analyzers (`<AnalysisLevel>latest-recommended</AnalysisLevel>`), `<Nullable>enable</Nullable>` and xUnit for tests.

Cite rules by ID (for example `HCL-NET-006`). **Fix** says whether `fix` mode may apply the rule mechanically (`safe`) or must list it for a human (`manual`).

## Rule index

| ID | Rule | Severity | Category | Fix |
|---|---|---|---|---|
| HCL-NET-001 | .NET naming conventions | error | naming | manual |
| HCL-NET-002 | Async methods end in `Async` | warn | naming | manual |
| HCL-NET-003 | Enable nullable reference types | error | structure | manual |
| HCL-NET-004 | Use file-scoped namespaces | info | formatting | safe |
| HCL-NET-005 | Enforce style with `.editorconfig` and `dotnet format` | warn | formatting | safe |
| HCL-NET-006 | Async all the way: never block on tasks | error | banned-pattern | manual |
| HCL-NET-007 | No `async void` except event handlers | error | banned-pattern | manual |
| HCL-NET-008 | Accept and pass `CancellationToken` | warn | performance | manual |
| HCL-NET-009 | Rethrow with `throw;` | error | error-handling | safe |
| HCL-NET-010 | Handle exceptions globally as ProblemDetails | warn | error-handling | manual |
| HCL-NET-011 | Dispose with `using` declarations | error | error-handling | manual |
| HCL-NET-012 | Log with message templates, not interpolation | warn | logging | safe |
| HCL-NET-013 | Use `[LoggerMessage]` on hot paths | info | logging | manual |
| HCL-NET-014 | Options pattern with validation on start | warn | structure | manual |
| HCL-NET-015 | Create `HttpClient` through `IHttpClientFactory` | error | performance | manual |
| HCL-NET-016 | No captive dependencies | error | structure | manual |
| HCL-NET-017 | Records with `required`/`init` for DTOs | info | structure | manual |
| HCL-NET-018 | EF Core reads use `AsNoTracking` and projections | warn | performance | manual |
| HCL-NET-019 | Never build raw SQL by concatenation | error | security | manual |
| HCL-NET-020 | Use `TimeProvider` and UTC | warn | banned-pattern | manual |
| HCL-NET-021 | `ConfigureAwait(false)` in library code | info | performance | manual |
| HCL-NET-022 | Seal classes not designed for inheritance | info | structure | manual |
| HCL-NET-023 | xUnit tests named `Method_Scenario_Expected` | warn | testing | manual |
| HCL-NET-024 | Integration-test APIs with `WebApplicationFactory` | info | testing | manual |
| HCL-NET-025 | XML doc comments on public API | warn | docs | manual |

## Rules

### HCL-NET-001: .NET naming conventions
- **Severity:** error · **Category:** naming
- **Rationale:** PascalCase types and members, camelCase locals and parameters, `_camelCase` private fields, `I` prefix on interfaces.

**Bad**
```csharp
interface orderRepo { } class orderService { private int Count; public void get_total(int OrderId) { } }
```
**Good**
```csharp
interface IOrderRepository { } class OrderService { private int _count; public void GetTotal(int orderId) { } }
```

### HCL-NET-002: Async methods end in `Async`
- **Severity:** warn · **Category:** naming
- **Rationale:** The suffix tells callers to await; omit it only on ASP.NET Core controller actions.

**Bad**
```csharp
public Task<Order> GetOrder(int id);
```
**Good**
```csharp
public Task<Order> GetOrderAsync(int id, CancellationToken ct);
```

### HCL-NET-003: Enable nullable reference types
- **Severity:** error · **Category:** structure
- **Rationale:** The compiler then finds null-reference bugs before runtime.

**Bad**
```xml
<Nullable>disable</Nullable>
```
**Good**
```xml
<Nullable>enable</Nullable><TreatWarningsAsErrors>true</TreatWarningsAsErrors>
```

### HCL-NET-004: Use file-scoped namespaces
- **Severity:** info · **Category:** formatting
- **Rationale:** Removes one indentation level from every file (IDE0161).

**Bad**
```csharp
namespace Hcl.Orders { public class Order { } }
```
**Good**
```csharp
namespace Hcl.Orders;
public class Order { }
```

### HCL-NET-005: Enforce style with `.editorconfig` and `dotnet format`
- **Severity:** warn · **Category:** formatting
- **Rationale:** Analyzer severities in `.editorconfig` make the build itself enforce style.

**Bad**
```text
No .editorconfig; style left to each IDE.
```
**Good**
```ini
[*.cs]
dotnet_diagnostic.IDE0161.severity = warning
# CI: dotnet format --verify-no-changes
```

### HCL-NET-006: Async all the way: never block on tasks
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** `.Result`, `.Wait()` and `GetAwaiter().GetResult()` cause thread-pool starvation and deadlocks.

**Bad**
```csharp
var order = _repo.GetOrderAsync(id).Result;
```
**Good**
```csharp
var order = await _repo.GetOrderAsync(id, ct);
```

### HCL-NET-007: No `async void` except event handlers
- **Severity:** error · **Category:** banned-pattern
- **Rationale:** Exceptions from `async void` crash the process and cannot be awaited.

**Bad**
```csharp
public async void SendReceipt(Order o) { await _mail.SendAsync(o); }
```
**Good**
```csharp
public async Task SendReceiptAsync(Order o, CancellationToken ct) { await _mail.SendAsync(o, ct); }
```

### HCL-NET-008: Accept and pass `CancellationToken`
- **Severity:** warn · **Category:** performance
- **Rationale:** Cancelled requests should stop database and HTTP work instead of finishing it for nobody.

**Bad**
```csharp
public async Task<IResult> Get(int id) => Results.Ok(await _db.Orders.FindAsync(id));
```
**Good**
```csharp
public async Task<IResult> Get(int id, CancellationToken ct) => Results.Ok(await _db.Orders.FindAsync([id], ct));
```

### HCL-NET-009: Rethrow with `throw;`
- **Severity:** error · **Category:** error-handling
- **Rationale:** `throw ex;` resets the stack trace (CA2200).

**Bad**
```csharp
catch (DbUpdateException ex) { _log.LogError(ex, "Save failed"); throw ex; }
```
**Good**
```csharp
catch (DbUpdateException ex) { _log.LogError(ex, "Save failed"); throw; }
```

### HCL-NET-010: Handle exceptions globally as ProblemDetails
- **Severity:** warn · **Category:** error-handling
- **Rationale:** One `IExceptionHandler` gives consistent RFC 9457 bodies and hides stack traces.

**Bad**
```csharp
catch (Exception ex) { return StatusCode(500, ex.ToString()); } // in every action
```
**Good**
```csharp
builder.Services.AddProblemDetails().AddExceptionHandler<DomainExceptionHandler>();
app.UseExceptionHandler();
```

### HCL-NET-011: Dispose with `using` declarations
- **Severity:** error · **Category:** error-handling
- **Rationale:** Undisposed streams, connections and timers leak handles under load.

**Bad**
```csharp
var stream = File.OpenRead(path); Parse(stream);
```
**Good**
```csharp
using var stream = File.OpenRead(path);
Parse(stream);
```

### HCL-NET-012: Log with message templates, not interpolation
- **Severity:** warn · **Category:** logging
- **Rationale:** Templates keep named properties for structured search and skip formatting when disabled (CA2254).

**Bad**
```csharp
_logger.LogInformation($"Order {order.Id} shipped to {order.Country}");
```
**Good**
```csharp
_logger.LogInformation("Order {OrderId} shipped to {Country}", order.Id, order.Country);
```

### HCL-NET-013: Use `[LoggerMessage]` on hot paths
- **Severity:** info · **Category:** logging
- **Rationale:** The source generator avoids boxing and parsing on every call.

**Bad**
```csharp
_logger.LogDebug("Cache hit {Key}", key); // called thousands of times a second
```
**Good**
```csharp
[LoggerMessage(Level = LogLevel.Debug, Message = "Cache hit {Key}")]
static partial void LogCacheHit(ILogger logger, string key);
```

### HCL-NET-014: Options pattern with validation on start
- **Severity:** warn · **Category:** structure
- **Rationale:** Bad config fails at startup, not on the first request that reads it.

**Bad**
```csharp
var timeout = int.Parse(_config["Payments:TimeoutSeconds"]!);
```
**Good**
```csharp
builder.Services.AddOptions<PaymentOptions>().BindConfiguration("Payments")
    .ValidateDataAnnotations().ValidateOnStart();
```

### HCL-NET-015: Create `HttpClient` through `IHttpClientFactory`
- **Severity:** error · **Category:** performance
- **Rationale:** `new HttpClient()` per call exhausts sockets; a static one ignores DNS changes.

**Bad**
```csharp
using var client = new HttpClient(); var rate = await client.GetStringAsync(url);
```
**Good**
```csharp
builder.Services.AddHttpClient<RatesClient>(c => { c.BaseAddress = new(opts.BaseUrl); c.Timeout = TimeSpan.FromSeconds(5); });
```

### HCL-NET-016: No captive dependencies
- **Severity:** error · **Category:** structure
- **Rationale:** A singleton holding a scoped `DbContext` shares it across requests and threads.

**Bad**
```csharp
builder.Services.AddSingleton<PricingCache>(); // ctor takes AppDbContext (scoped)
```
**Good**
```csharp
builder.Services.AddSingleton<PricingCache>(); // ctor takes IServiceScopeFactory, creates a scope per refresh
```

### HCL-NET-017: Records with `required`/`init` for DTOs
- **Severity:** info · **Category:** structure
- **Rationale:** Immutable DTOs with required members cannot be half-initialised.

**Bad**
```csharp
public class OrderDto { public string Sku { get; set; } public int Quantity { get; set; } }
```
**Good**
```csharp
public sealed record OrderDto { public required string Sku { get; init; } public required int Quantity { get; init; } }
```

### HCL-NET-018: EF Core reads use `AsNoTracking` and projections
- **Severity:** warn · **Category:** performance
- **Rationale:** Tracking and loading whole entities for read-only queries wastes memory and CPU.

**Bad**
```csharp
var names = (await _db.Customers.ToListAsync(ct)).Select(c => c.Name);
```
**Good**
```csharp
var names = await _db.Customers.AsNoTracking().Select(c => c.Name).ToListAsync(ct);
```

### HCL-NET-019: Never build raw SQL by concatenation
- **Severity:** error · **Category:** security
- **Rationale:** Concatenated SQL is injectable; `FromSql` with an interpolated string parameterises it.

**Bad**
```csharp
_db.Orders.FromSqlRaw("SELECT * FROM Orders WHERE Status = '" + status + "'");
```
**Good**
```csharp
_db.Orders.FromSql($"SELECT * FROM Orders WHERE Status = {status}");
```

### HCL-NET-020: Use `TimeProvider` and UTC
- **Severity:** warn · **Category:** banned-pattern
- **Rationale:** `DateTime.Now` is local and untestable; .NET 8 `TimeProvider` can be faked in tests.

**Bad**
```csharp
if (DateTime.Now > token.Expiry) { ... }
```
**Good**
```csharp
if (_time.GetUtcNow() > token.ExpiresAt) { ... } // TimeProvider injected; FakeTimeProvider in tests
```

### HCL-NET-021: `ConfigureAwait(false)` in library code
- **Severity:** info · **Category:** performance
- **Rationale:** Libraries should not resume on a caller's synchronization context; app code in ASP.NET Core needn't bother.

**Bad**
```csharp
var json = await stream.ReadToEndAsync(ct); // shared NuGet library
```
**Good**
```csharp
var json = await stream.ReadToEndAsync(ct).ConfigureAwait(false);
```

### HCL-NET-022: Seal classes not designed for inheritance
- **Severity:** info · **Category:** structure
- **Rationale:** Sealing states intent and enables devirtualisation (CA1852).

**Bad**
```csharp
public class InvoiceNumberGenerator { }
```
**Good**
```csharp
public sealed class InvoiceNumberGenerator { }
```

### HCL-NET-023: xUnit tests named `Method_Scenario_Expected`
- **Severity:** warn · **Category:** testing
- **Rationale:** The name states the behaviour under test; Arrange-Act-Assert keeps the body readable.

**Bad**
```csharp
[Fact] public void Test1() { Assert.True(_svc.Price(cart) == 90m); }
```
**Good**
```csharp
[Fact] public void Price_CartAboveThreshold_AppliesTenPercentDiscount() { Assert.Equal(90m, _svc.Price(cart)); }
```

### HCL-NET-024: Integration-test APIs with `WebApplicationFactory`
- **Severity:** info · **Category:** testing
- **Rationale:** Exercises routing, filters, model binding and DI exactly as in production.

**Bad**
```csharp
var result = new OrdersController(fakeService).Get(1); // skips middleware and binding
```
**Good**
```csharp
public class OrdersApiTests(WebApplicationFactory<Program> f) : IClassFixture<WebApplicationFactory<Program>>
{ [Fact] public async Task Get_Unknown_Returns404() => Assert.Equal(HttpStatusCode.NotFound, (await f.CreateClient().GetAsync("/orders/0")).StatusCode); }
```

### HCL-NET-025: XML doc comments on public API
- **Severity:** warn · **Category:** docs
- **Rationale:** Docs feed IntelliSense and OpenAPI; `GenerateDocumentationFile` makes missing ones warnings (CS1591).

**Bad**
```csharp
public Money Convert(Money amount, string currency) { ... }
```
**Good**
```csharp
/// <summary>Converts <paramref name="amount"/> to <paramref name="currency"/> at today's rate.</summary>
/// <exception cref="UnknownCurrencyException">The ISO 4217 code is not supported.</exception>
public Money Convert(Money amount, string currency) { ... }
```
