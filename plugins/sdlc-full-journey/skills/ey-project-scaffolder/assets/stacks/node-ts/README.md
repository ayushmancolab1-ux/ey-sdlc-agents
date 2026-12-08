# Stack template: Node.js + TypeScript

Tooling for a Node.js 20+ service or library written in TypeScript, using ESLint 9 (flat config), Prettier, Vitest or Jest, and Husky with lint-staged.

## What is created
| File in this folder | Goes to | Purpose |
|---|---|---|
| `.editorconfig` | `.editorconfig` | Indentation, line endings, charset |
| `eslint.config.mjs` | `eslint.config.mjs` | ESLint + typescript-eslint recommended rules, Prettier-compatible |
| `.prettierrc.json` | `.prettierrc.json` | Formatting |
| `ci-github-actions.yml` | `.github/workflows/ci.yml` | CI on GitHub Actions |
| `ci-azure-devops.yml` | `azure-pipelines.yml` | CI on Azure DevOps |

## Dev dependencies (list and get a yes before installing)
`typescript`, `eslint`, `@eslint/js`, `typescript-eslint`, `globals`, `eslint-config-prettier`, `prettier`, `vitest`, `@vitest/coverage-v8`, `husky`, `lint-staged`. Use Jest instead of Vitest if the repo already does.

## `package.json` changes (merge, show the diff)
```json
{
  "scripts": {
    "build": "tsc -p tsconfig.json",
    "lint": "eslint .",
    "format": "prettier --write .",
    "format:check": "prettier --check .",
    "test": "vitest run",
    "test:ci": "vitest run --coverage --coverage.reporter=cobertura --coverage.reporter=text --reporter=default --reporter=junit --outputFile.junit=junit.xml",
    "prepare": "husky"
  },
  "lint-staged": {
    "*.{ts,js,mjs}": ["eslint --fix", "prettier --write"],
    "*.{json,md,yml,yaml}": "prettier --write"
  }
}
```
With Jest: `"test:ci": "jest --ci --coverage --coverageReporters=cobertura --coverageReporters=text --reporters=default --reporters=jest-junit"` (add `jest-junit`).

## Pre-commit hook
`npm install` runs `prepare`, which installs Husky. Create `.husky/pre-commit` containing `npx lint-staged`.

## Folder layout
```
src/            # application code; index.ts is the entry point
src/<module>/   # one folder per module, with its tests next to it as *.test.ts
dist/           # build output (gitignored)
```

## tsconfig essentials
`"strict": true`, `"noUncheckedIndexedAccess": true`, `"module"`/`"moduleResolution"` set to `"NodeNext"`, `"outDir": "dist"`, `"rootDir": "src"`.

## Adjust before copying
- Node version (20 in the CI templates) to match `.nvmrc` or `engines`.
- Package manager: replace `npm ci` with `pnpm install --frozen-lockfile` or `yarn install --immutable` if the repo uses them.
