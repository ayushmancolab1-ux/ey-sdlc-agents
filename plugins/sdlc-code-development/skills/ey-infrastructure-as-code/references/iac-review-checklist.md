# IaC review checklist

Every "no" is either fixed or listed in the summary with the reason.

## Structure
- [ ] An existing internal or approved module was reused where one fits.
- [ ] Files follow the repo's layout; environment differences live in variables or values files, not copied code.
- [ ] Variables have types, descriptions and `validation` blocks where values are constrained; outputs have descriptions.
- [ ] No hardcoded subscription, account, tenant, project or resource IDs.

## Standards
- [ ] Names follow the pattern in [platform standards](platform-standards.md).
- [ ] Every taggable resource carries all mandatory tags or labels.
- [ ] Provider, module and chart versions are pinned; the lock file is committed.
- [ ] State is remote, encrypted and locked; no state or plan files in git.

## Security
- [ ] Identities are managed or federated; no long-lived keys created or output.
- [ ] Every role assignment is least privilege at the narrowest scope; no wildcards.
- [ ] Data services have public access disabled and private connectivity.
- [ ] Encryption at rest and TLS 1.2+ in transit; HTTPS only.
- [ ] Secrets come from the vault by reference; no secret values in `*.tfvars`, parameters files or `values.yaml`.
- [ ] Outputs that carry sensitive values are marked `sensitive = true` / `@secure()`.

## Kubernetes (if present)
- [ ] Requests and limits, non-root, read-only root filesystem, no privilege escalation, capabilities dropped.
- [ ] Images pinned by digest or immutable tag from the approved registry.
- [ ] Probes, PodDisruptionBudget and a default-deny NetworkPolicy.

## Plan review
- [ ] Every `destroy` and `-/+ replace` is explained; stateful replacements are flagged as blockers.
- [ ] IAM, network and firewall changes are listed separately for the reviewer.
- [ ] `prevent_destroy` or deletion locks protect production data stores.

## Validation
- [ ] `fmt`, `validate`/`build`, linters and scanners ran with no new findings, or the summary says what wasn't run and why.
