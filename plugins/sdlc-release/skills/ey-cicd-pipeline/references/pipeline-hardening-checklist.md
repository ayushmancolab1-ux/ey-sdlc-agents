# Pipeline hardening checklist

> **REPLACE WITH EY OFFICIAL**: industry-default content until EY's official CI/CD security baseline is supplied.

Mark each item Done, Not applicable (with a reason) or Open (listed for the user). Items marked **B** are blocking for any pipeline that deploys to production.

## Identity and secrets
- [ ] **B** Cloud access uses OIDC / workload identity federation, not stored access keys or service principal passwords.
- [ ] **B** No secret values in pipeline files, variables files or scripts; secrets come from the platform store or a vault.
- [ ] Secrets are scoped to the environment that needs them, not the whole repository or project.
- [ ] Secrets are never echoed; `set -x` and verbose flags are off in steps that touch them.
- [ ] Pull requests from forks get no secrets and no write token (`pull_request`, not `pull_request_target`, for untrusted code).

## Permissions
- [ ] **B** The default job token is read-only (`permissions: contents: read` in GitHub Actions; limited job token scope in GitLab; scoped service connections in Azure DevOps).
- [ ] Write permissions are granted per job, only where needed (for example `id-token: write` on the deploy job only).
- [ ] Self-hosted runners are not used for public or fork-triggered jobs; they are ephemeral where possible.

## Supply chain
- [ ] **B** Third-party actions, orbs, templates and shared libraries are pinned to a full commit SHA or immutable version.
- [ ] Container images are pinned by digest; base images come from an approved registry.
- [ ] Dependencies install from the lockfile (`npm ci`, `mvn -B --no-transfer-progress`, `pip install --require-hashes` where used).
- [ ] The artefact is built once, checksummed or signed, and the same artefact is promoted to each environment.
- [ ] An SBOM is produced for release builds.

## Gates
- [ ] **B** Unit tests run and fail the build on failure.
- [ ] Coverage threshold matches `testing.coverage_threshold` in the profile (default 80%).
- [ ] Secrets scan, dependency audit and SAST run on every pull request and fail at the agreed severity.
- [ ] Gates fail closed: no `continue-on-error`, `allow_failure: true` or `|| true` on a gate without a recorded waiver.
- [ ] Required status checks match the job names the pipeline actually produces.

## Environments and approvals
- [ ] **B** Production deploys run in a protected environment with at least one required reviewer who is not the change author.
- [ ] Deploys are limited to protected branches or tags.
- [ ] `concurrency` (or equivalent) prevents two deploys to the same environment at once.
- [ ] Every job has a timeout.

## Reliability and speed
- [ ] Dependency caches are keyed on the lockfile hash and restored before install.
- [ ] Independent jobs run in parallel; cheap checks (lint, format) run first.
- [ ] Flaky steps are fixed or quarantined with a ticket, not retried blindly.
- [ ] Logs and test reports are uploaded as artefacts with a retention period.
