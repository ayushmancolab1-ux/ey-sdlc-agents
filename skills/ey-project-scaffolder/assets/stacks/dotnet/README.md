# Stack template: .NET (C#)

Tooling for a .NET 8+ solution. Generate projects with `dotnet new` (for example `dotnet new webapi`, `dotnet new xunit`) first; this template adds the shared build settings, code style and CI.

## What is created
| File in this folder | Goes to | Purpose |
|---|---|---|
| `.editorconfig` | `.editorconfig` (solution root) | Formatting plus C# code-style and naming rules, enforced by `dotnet format` and the build |
| `Directory.Build.props` | `Directory.Build.props` (solution root) | Nullable, analyzers, warnings as errors, deterministic CI builds for every project |
| `ci-github-actions.yml` | `.github/workflows/ci.yml` | CI on GitHub Actions |
| `ci-azure-devops.yml` | `azure-pipelines.yml` | CI on Azure DevOps |

If the repo already has a `Directory.Build.props`, merge the properties and show the diff.

## Folder layout
```
<Solution>.sln
src/<Company>.<Product>.Api/
src/<Company>.<Product>.Domain/
src/<Company>.<Product>.Infrastructure/
tests/<Company>.<Product>.UnitTests/
tests/<Company>.<Product>.IntegrationTests/
```

## Tests and coverage
- xUnit (or NUnit if the repo uses it) with `coverlet.collector` in each test project, so `--collect:"XPlat Code Coverage"` writes Cobertura XML.
- Name test projects `*.UnitTests` / `*.IntegrationTests` so CI can filter them.

## Formatting and linting
- `dotnet format --verify-no-changes` is the format and style check; `dotnet format` fixes.
- `AnalysisLevel=latest-recommended` turns on the .NET analyzers (including security rules). `TreatWarningsAsErrors` makes CI fail on them. On an existing codebase with many warnings, start with `TreatWarningsAsErrors=false` and say so.

## Pre-commit hook
Use Husky.Net (`dotnet tool install Husky`) with a task running `dotnet format --verify-no-changes --include <staged files>`, or the `pre-commit` framework with a local hook. List the tool before installing it.

## Adjust before copying
- The SDK version (`8.0.x` in the CI templates) to match `global.json` or the projects' target framework.
- The solution file name if there are several.
