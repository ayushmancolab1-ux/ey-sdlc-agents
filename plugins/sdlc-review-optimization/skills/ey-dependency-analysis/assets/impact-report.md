# Impact analysis: <change title>

| Field | Value |
|---|---|
| Date | YYYY-MM-DD |
| Change | <`git diff <base>...HEAD`: N files / "upgrade lib X 2.x → 3.x" / planned change> |
| Changed symbols | <classes, endpoints, tables, fields, topics, config keys> |
| Depth analysed | <e.g. 3 levels, stopped at public boundaries> |
| Tools used | <ey-repo-map, ey-test-impact-select, ey-sf-metadata-inventory, … or "manual tracing"> |
| **Overall impact** | **High / Medium / Low** |

## Summary
<2–4 sentences: what the change touches, any breaking changes, the riskiest area, and the recommended test scope in one line.>

| High | Medium | Low | Breaking changes | New cycles | New layering violations |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 |

## Dependency graph

```mermaid
graph LR
  classDef changed fill:#ffe600,stroke:#2e2e38,color:#2e2e38
  classDef high stroke:#d32f2f,stroke-width:3px
  classDef medium stroke:#f57c00,stroke-width:2px
  Changed[module/changed]:::changed --> A[dependant-a]:::high
  Changed --> B[dependant-b]:::medium
  A --> API[[public boundary]]:::high
  B -.-> C[inferred dependant]
```

Legend: yellow = changed; red border = High; orange border = Medium; `[[ ]]` = public boundary; dashed = inferred link.

## Impacted areas

| # | Area (module / service / consumer) | Depends on | Evidence (`file:line`) | Contract change | Impact | Confidence | Owner / consumer to notify |
|---|---|---|---|---|---|---|---|
| 1 | `pricing` | `shared/Money` | `pricing/Calc.java:88` | Behaviour (rounding) | High | high | Pricing team |
| 2 | `orders` | `shared/Money` | `orders/Order.java:41` | None (compile only) | Low | high | — |

## Breaking changes
- <symbol / endpoint / field>: <what changes> → <affected consumers> → <mitigation: version, deprecation window, coordinated release>

## Library changes (if an upgrade)

| Library | From | To | Direct? | Breaking APIs used by this project | Notes |
|---|---|---|---|---|---|
| <name> | x.y.z | a.b.c | yes | <list with `file:line`, or none> | <runtime version requirements, peer deps> |

## Structure findings

### Circular dependencies
- <A → B → A> (new / existing)

### Layering violations
- <`web/OrderController` imports `persistence/OrderRepository`> (new / existing), rule: <controller must go through service>

## Recommended test scope

| Order | Area | Tests to run | Gap (no test found) | Boundary test needed |
|---|---|---|---|---|
| 1 | pricing | `PricingCalcTest`, `DiscountTest` | rounding at 0.005 | — |
| 2 | REST /orders | `OrdersApiIT` | — | contract test for `total` field |

Suggested commands: <from ey-test-impact-select or the project's runner>

## Deployment impact
- Units that must ship together: <services, packages, migrations, Salesforce metadata>
- Ordering constraints: <e.g. DB migration before service; consumers before producer removes field>
- Configuration or feature flags to set: <list>

## Assumptions and limits
- <links inferred rather than traced, repos not available, depth limits>
