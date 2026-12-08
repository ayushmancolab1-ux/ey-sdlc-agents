# C4 diagrams in Mermaid

The C4 model (c4model.com) describes software at four zoom levels: **Context**, **Containers**, **Components** and **Code**. This skill draws Level 1 and Level 2. Level 3 (components) belongs to **ey-technical-design**.

Mermaid has a C4 syntax (`C4Context`, `C4Container`), but it renders inconsistently across hosts and its layout is hard to control. **Default to `flowchart` with C4 conventions**; it renders everywhere Mermaid does (GitHub, Azure DevOps wikis, most IDE previews). Use native C4 syntax only if the team already does.

## Conventions
- Every element has a **name**, a **type** in brackets and a **one-line responsibility**.
- Every arrow has a **label with intent and protocol**: `"Places orders [HTTPS/JSON]"`. An unlabelled arrow is ambiguous.
- Draw the system boundary as a `subgraph`. External systems and people sit outside it.
- Show data stores as cylinders (`[( )]`), people as rounded nodes, and mark external systems with the `ext` class.
- Keep it under about 15 elements per diagram. Split if bigger.
- Use the same element names in the diagrams, ADRs and design docs.

## Level 1: System context
Who uses the system and which systems it talks to. No technology choices inside the boundary.

```mermaid
flowchart LR
  customer(["Customer<br/>[Person]<br/>Buys products online"])
  agent(["Support agent<br/>[Person]<br/>Handles order queries"])
  shop["Online Shop<br/>[Software system]<br/>Lets customers browse, order and pay"]
  pay["Payment Provider<br/>[External system]<br/>Authorises card payments"]
  crm["CRM<br/>[External system]<br/>Holds customer records"]

  customer -- "Browses and orders [HTTPS]" --> shop
  agent -- "Looks up orders [HTTPS]" --> shop
  shop -- "Authorises payments [HTTPS/JSON]" --> pay
  shop -- "Reads customer profile [REST]" --> crm

  classDef ext fill:#eeeeee,stroke:#777777,color:#333333
  class pay,crm ext
```

## Level 2: Containers
The deployable or runnable units inside the boundary (apps, services, databases, queues) and the technology of each.

```mermaid
flowchart LR
  customer(["Customer<br/>[Person]"])
  pay["Payment Provider<br/>[External system]"]

  subgraph shop["Online Shop [Software system]"]
    web["Web App<br/>[Container: React SPA]<br/>Product, cart and checkout UI"]
    api["Order API<br/>[Container: Spring Boot]<br/>Orders, pricing, payment orchestration"]
    db[("Order DB<br/>[Container: PostgreSQL]<br/>Orders, outbox")]
    bus[["Event Bus<br/>[Container: message broker]<br/>Order events"]]
    worker["Notification Worker<br/>[Container: Node.js]<br/>Sends confirmations"]
  end

  customer -- "Uses [HTTPS]" --> web
  web -- "Calls [HTTPS/JSON]" --> api
  api -- "Reads/writes [JDBC]" --> db
  api -- "Authorises [HTTPS/JSON]" --> pay
  api -- "Publishes OrderPaid [AMQP]" --> bus
  bus -- "Delivers OrderPaid [AMQP]" --> worker

  classDef ext fill:#eeeeee,stroke:#777777,color:#333333
  class pay ext
```

## Salesforce example (Level 2)
On Salesforce, containers are typically the org (with Apex, LWC and Flows as parts of it), external services reached through Named Credentials, and middleware.

```mermaid
flowchart LR
  rep(["Sales rep<br/>[Person]"])
  subgraph org["Sales Cloud org [Software system]"]
    lwc["Quote UI<br/>[Container: LWC]<br/>Quote builder"]
    apex["Quote Service<br/>[Container: Apex]<br/>Pricing rules, callouts"]
    data[("Org data<br/>[Container: Salesforce objects]<br/>Opportunity, Quote")]
  end
  erp["ERP<br/>[External system]<br/>Price lists, orders"]

  rep -- "Builds quotes [Lightning]" --> lwc
  lwc -- "Calls [Apex @AuraEnabled]" --> apex
  apex -- "Reads/writes [SOQL/DML]" --> data
  apex -- "Fetches prices [REST via Named Credential]" --> erp

  classDef ext fill:#eeeeee,stroke:#777777,color:#333333
  class erp ext
```

## Optional: deployment or dynamic views
- **Dynamic view:** for one important flow, a `sequenceDiagram` between containers (keep detailed sequences for ey-technical-design).
- **Deployment view:** a `flowchart` with subgraphs for environments, regions or clusters, when availability NFRs depend on it.

## Checklist before publishing
- [ ] Both diagrams render (paste into a Mermaid preview).
- [ ] Every element has a type and responsibility; every arrow has intent and protocol.
- [ ] Container technologies match the profile stack or an ADR.
- [ ] External systems are outside the boundary and styled as external.
- [ ] Names match the ADRs and the overview text.
- [ ] No real hostnames, IP addresses or credentials.
