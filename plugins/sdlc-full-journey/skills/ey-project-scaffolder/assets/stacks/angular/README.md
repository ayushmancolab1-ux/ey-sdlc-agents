# Stack template: Angular

Tooling for an Angular workspace created with `ng new`. Adds angular-eslint (flat config), Prettier, Husky with lint-staged, and CI.

## What is created
| File in this folder | Goes to | Purpose |
|---|---|---|
| `.editorconfig` | `.editorconfig` (replaces the `ng new` default after a diff) | Indentation, line endings, charset |
| `eslint.config.mjs` | `eslint.config.mjs` | TypeScript, Angular and template accessibility rules |
| `.prettierrc.json` | `.prettierrc.json` | Formatting, with the Angular HTML parser for templates |
| `ci-github-actions.yml` | `.github/workflows/ci.yml` | CI on GitHub Actions |
| `ci-azure-devops.yml` | `azure-pipelines.yml` | CI on Azure DevOps |

## Setup
1. Run `ng add angular-eslint` (asks before installing). It adds the `lint` target to `angular.json`; then replace the generated config with this one after showing the diff, or keep theirs if the team has customised it.
2. Dev dependencies (list and get a yes): `prettier`, `eslint-config-prettier`, `husky`, `lint-staged`.

## `package.json` changes (merge, show the diff)
Pick the `test:ci` line for the workspace's test runner (check the `test` target in `angular.json`):
```json
{
  "scripts": {
    "build": "ng build --configuration production",
    "lint": "ng lint",
    "format": "prettier --write .",
    "format:check": "prettier --check .",
    "test:ci": "ng test --watch=false --coverage",
    "prepare": "husky"
  },
  "lint-staged": {
    "*.{ts,html}": ["eslint --fix", "prettier --write"],
    "*.{scss,css,json,md}": "prettier --write"
  }
}
```
- Vitest runner (`@angular/build:unit-test`): `ng test --watch=false --coverage`, and add `cobertura` to the coverage reporters.
- Karma runner: `ng test --watch=false --browsers=ChromeHeadless --code-coverage`, and add `{ type: 'cobertura' }` to `coverageReporter.reporters` in `karma.conf.js` (generate it with `ng generate config karma` if missing).

## Pre-commit hook
`npm install` runs `prepare`, which installs Husky. Create `.husky/pre-commit` containing `npx lint-staged`.

## Folder layout
```
src/app/core/       # singleton services, interceptors, guards
src/app/shared/     # reusable components, pipes, directives
src/app/features/   # one folder per feature, lazy-loaded routes
```

## Adjust before copying
- Component selector prefix (`app`) in `eslint.config.mjs` to the workspace prefix in `angular.json`.
- Node version (20) to match the Angular version's supported range.
