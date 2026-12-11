# Platform standards for infrastructure as code

> **REPLACE WITH EY OFFICIAL** platform, naming, tagging and landing-zone standards. The rules below are sensible defaults so the skill works before the official pack is loaded. Project standards in `.ey-agents/standards/` override this file.

## Naming
- Pattern: `<org>-<app>-<env>-<region>-<resource-type>[-<nn>]`, lowercase, hyphen-separated, e.g. `acme-orders-dev-weu-pg-01`.
- Respect each provider's limits (storage accounts: 3–24 lowercase letters and digits, no hyphens). Build names in one `locals` block, not in every resource.

## Mandatory tags or labels

| Key | Example | Purpose |
|---|---|---|
| `application` | `orders` | Cost and ownership |
| `environment` | `dev` / `test` / `prod` | Policy and cost |
| `owner` | team distribution list, never a person's name | Contact |
| `cost-centre` | `<code>` | Chargeback |
| `data-classification` | `public` / `internal` / `confidential` | Controls |
| `managed-by` | `terraform` / `bicep` / `helm` | Drift handling |

Apply tags once (Terraform `default_tags` on the AWS provider, a `tags` local merged into every Azure resource, `commonLabels` in Helm) so no resource is missed.

## Versions and state
- Pin `required_version` and every provider with `~>` to a minor version; commit `.terraform.lock.hcl`.
- Pin module sources to a tag or version, never a branch.
- Remote state per environment, encrypted, with locking (Azure Storage with lease, S3 with DynamoDB or native lockfile, Terraform Cloud). Never commit `*.tfstate`, `*.tfplan` or `.terraform/`.

## Identity and access
- Workloads use managed identities, IAM roles or workload identity, not keys.
- Grant the narrowest built-in or custom role at the narrowest scope (resource > resource group > subscription).
- No `*` in IAM actions or resources. No `Owner`, `Contributor` at subscription, `AdministratorAccess` or `cluster-admin` for workloads.

## Network
- Data services (databases, storage, key vaults, caches) use private endpoints or VPC endpoints, with public network access disabled.
- Ingress only through the approved gateway or load balancer; no `0.0.0.0/0` on management ports (22, 3389, database ports).

## Data protection
- Encryption at rest on (customer-managed keys where the data classification requires them).
- TLS 1.2 or later; HTTPS only.
- Backups and soft delete or deletion protection on stateful resources in `prod`.

## Kubernetes workloads
- Resource `requests` and `limits` set on every container.
- `runAsNonRoot: true`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, drop all capabilities.
- Image by digest or immutable tag from the approved registry; never `:latest`.
- Liveness and readiness probes, a PodDisruptionBudget for replicated workloads, and a NetworkPolicy that denies by default.
- Secrets from the external secrets operator or CSI driver, not plain `Secret` manifests in git.

## Allowed regions
- <list the approved regions here>; anything else needs an exception reference.
