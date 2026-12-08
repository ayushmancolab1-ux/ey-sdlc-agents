# Stack template: Python

Tooling for a Python 3.11+ service or library with a `pyproject.toml`: ruff for linting and formatting, pytest with coverage, and the `pre-commit` framework.

## What is created
| File in this folder | Goes to | Purpose |
|---|---|---|
| `.editorconfig` | `.editorconfig` | Indentation, line endings, charset |
| `ruff.toml` | `ruff.toml` (or merge into `[tool.ruff]` in `pyproject.toml` if the repo keeps config there) | Lint rules, import sorting, formatter settings |
| `.pre-commit-config.yaml` | `.pre-commit-config.yaml` | Runs ruff on staged files before each commit |
| `ci-github-actions.yml` | `.github/workflows/ci.yml` | CI on GitHub Actions |
| `ci-azure-devops.yml` | `azure-pipelines.yml` | CI on Azure DevOps |

## `pyproject.toml` changes (merge, show the diff)
```toml
[project.optional-dependencies]
dev = ["pytest", "pytest-cov", "ruff", "pre-commit"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra --strict-markers"

[tool.coverage.run]
branch = true
source = ["src"]

[tool.coverage.report]
fail_under = 80   # from testing.coverage_threshold in the profile
show_missing = true
```
If the repo uses uv or Poetry, use its dependency groups instead of `optional-dependencies`, and replace the install step in CI with `uv sync --locked` or `poetry install`.

## Pre-commit hook
`pre-commit install` once per clone (add it to the README's setup steps).

## Folder layout
```
src/<package>/      # importable package (src layout avoids accidental imports from the repo root)
tests/              # pytest tests mirroring the package structure
pyproject.toml
```

## Adjust before copying
- `target-version` in `ruff.toml` and the Python version in CI to match `requires-python`.
- Nothing in `.pre-commit-config.yaml`: its local hooks use the ruff from the dev dependencies.
