# Data modelling checklist

## Levels of model
| Level | Contains | Audience |
|---|---|---|
| Conceptual | Entities and relationships in business terms | Business, product owner |
| Logical | Attributes, logical types, identifiers, cardinality; no product specifics | Analysts, architects |
| Physical | Tables or objects, columns, types, constraints, indexes for one product | Developers, DBAs |

## Mermaid erDiagram example
```mermaid
erDiagram
  CUSTOMER ||--o{ ORDER : places
  ORDER ||--|{ ORDER_LINE : contains
  PRODUCT ||--o{ ORDER_LINE : "appears in"
  CUSTOMER {
    uuid id PK
    string email UK "PII: confidential"
    string display_name "PII: confidential"
    timestamp created_at
  }
  ORDER {
    uuid id PK
    uuid customer_id FK
    decimal total_amount
    string currency
    string status
  }
```

## Normalisation
- [ ] **1NF**: every attribute is atomic; no repeating groups or comma-separated lists; each row is identified by a key.
- [ ] **2NF**: no attribute depends on only part of a composite key.
- [ ] **3NF**: no attribute depends on another non-key attribute (move it to its own entity).
- [ ] Many-to-many relationships use an associative entity, which may carry its own attributes (dates, roles).
- [ ] Every denormalisation names the query it serves and how it is kept consistent (trigger, application write, scheduled rebuild).

## Keys and constraints
- [ ] Every table has a primary key. Surrogate keys (UUID or identity) by default; natural keys only if stable, unique and never reused. Natural business identifiers get a unique constraint either way.
- [ ] Foreign keys are declared, with a deliberate delete rule (restrict by default; cascade only for owned children).
- [ ] Nullability is explicit and matches the business rule.
- [ ] Enumerations use a check constraint or reference table, consistently with the repository.
- [ ] Indexes support named query patterns; foreign keys used in joins are indexed; no duplicate or unused indexes.
- [ ] Money is decimal with a currency; timestamps are UTC; no floating point for amounts.
- [ ] Audit columns, soft delete, version and tenant ID follow the existing pattern.

## Salesforce specifics
- [ ] Standard objects reused before creating custom ones.
- [ ] Master-detail only where the child cannot exist alone and should inherit sharing; lookup otherwise.
- [ ] External ID fields for integration keys.
- [ ] Field-level security and sharing model noted for each sensitive field.

## Data classification
> **REPLACE WITH EY OFFICIAL**: industry-default classification until EY's official data classification and retention policy is supplied.

| Class | Examples | Handling |
|---|---|---|
| Public | Product names, published prices | No restriction |
| Internal | Internal IDs, status codes, audit timestamps | Access by authenticated staff |
| Confidential (PII) | Name, email, phone, address, date of birth, IP address | Least-privilege access; masked in non-production; purpose recorded |
| Restricted (special category / highly sensitive) | National ID, passport, health, biometrics, bank or card numbers, credentials | Encrypted at rest (field level where supported); never in logs; masked or synthetic in non-production; access logged |

Data dictionary columns:

| Entity | Attribute | Description | Type | Null | Allowed values | Source | Owner | Classification | Retention | Notes |
|---|---|---|---|---|---|---|---|---|---|---|

- Retention: state a period and trigger ("7 years after account closure") or `TBC` with an open question.
- Purpose: every Confidential or Restricted attribute names the story or rule that needs it.
