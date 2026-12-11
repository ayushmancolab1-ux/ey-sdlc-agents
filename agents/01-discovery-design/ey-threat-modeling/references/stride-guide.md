> **REPLACE WITH EY OFFICIAL**: industry-default content until EY's official threat modelling and risk rating standard is supplied.

# STRIDE guide

## Categories
| Threat | Property violated | Ask | Typical mitigations |
|---|---|---|---|
| **S**poofing | Authentication | Can someone pretend to be a user, service or component? | Strong authentication, MFA, mutual TLS, signed tokens with audience and issuer checks |
| **T**ampering | Integrity | Can data in transit, at rest or in a request be changed? | TLS, input validation, signatures or MACs, parameterised queries, immutable storage |
| **R**epudiation | Non-repudiation | Could someone deny an action and we couldn't prove it? | Tamper-evident audit logs with user, time and action; clock sync |
| **I**nformation disclosure | Confidentiality | Can data leak to someone not entitled to it? | Authorisation checks, encryption, masking, minimal error messages, no secrets in logs |
| **D**enial of service | Availability | Can someone exhaust or block the service? | Rate limits, quotas, timeouts, size limits, autoscaling, circuit breakers |
| **E**levation of privilege | Authorisation | Can someone do more than they're allowed to? | Least privilege, server-side authorisation on every request, role checks, sandboxing |

## Which categories apply to which element
| Element | S | T | R | I | D | E |
|---|---|---|---|---|---|---|
| External entity (user, partner system) | ✓ | | ✓ | | | |
| Process (service, function, job) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Data store (database, bucket, queue) | | ✓ | ✓* | ✓ | ✓ | |
| Data flow (API call, message, file transfer) | | ✓ | | ✓ | ✓ | |

\* Repudiation applies to data stores that hold audit logs.

## Data-flow diagram in Mermaid
```mermaid
flowchart LR
  U([E1: Customer browser])
  subgraph TB1 [Trust boundary: Internet to DMZ]
    GW[P1: API gateway]
  end
  subgraph TB2 [Trust boundary: Internal network]
    SVC[P2: Orders service]
    DB[(DS1: Orders database)]
  end
  PSP([E2: Payment provider])
  U -- "F1: HTTPS order request" --> GW
  GW -- "F2: JWT-authenticated call" --> SVC
  SVC -- "F3: SQL" --> DB
  SVC -- "F4: HTTPS payment intent" --> PSP
```

## Rating
| Score | Likelihood | Impact |
|---|---|---|
| 1 | Needs insider access plus rare conditions | Minor, no sensitive data |
| 2 | Needs authenticated access and skill | Limited data or short outage |
| 3 | Reachable by any authenticated user | Personal data of some users, or a key function unavailable |
| 4 | Reachable anonymously with known techniques | Many users' personal data, financial loss or regulatory breach |
| 5 | Trivial, automated tooling exists | Whole-system compromise, restricted data, safety impact |

Risk = likelihood × impact. **High** 15-25, **Medium** 8-14, **Low** 1-7. High residual risk needs mitigation or acceptance by a named risk owner before build.

## Threat register template
```markdown
| ID | Element / flow | STRIDE | Threat scenario | L | I | Risk | Existing controls | Proposed mitigation (testable) | Control ref | Residual L×I | Treatment | Owner | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T-001 | F1 | S | Attacker replays a stolen session token from a shared device to place orders | 3 | 4 | 12 | Session cookie Secure, HttpOnly | Short token lifetime, rotate on privilege change, bind refresh to device | ASVS V3 | 2×4=8 | Mitigate | Tech lead | Open |
```

## Common threats to check
- Broken object-level authorisation: user changes an ID in the URL and sees another user's record.
- Missing authorisation on internal service-to-service calls ("it's internal" is an assumption, not a control).
- File upload: type spoofing, oversized files, path traversal, malware, public bucket exposure.
- Webhooks and callbacks: unsigned payloads, replay, server-side request forgery through user-supplied URLs.
- Secrets in configuration, logs, client bundles or CI variables visible to forks.
- Admin and support tools reachable from the internet or lacking MFA.
- Audit logs that the audited user can modify or delete.
- Unbounded queries, exports or batch sizes that allow resource exhaustion.
