# Stack template: React + TypeScript (Vite)

Tooling for a React single-page app created with `npm create vite@latest -- --template react-ts`. Adds ESLint 9 with hooks and accessibility rules, Prettier, Vitest with Testing Library, Husky and CI.

## What is created
| File in this folder | Goes to | Purpose |
|---|---|---|
| `.editorconfig` | `.editorconfig` | Indentation, line endings, charset |
| `eslint.config.mjs` | `eslint.config.mjs` (replaces the Vite default after a diff) | typescript-eslint, React Hooks and jsx-a11y rules, Prettier-compatible |
| `.prettierrc.json` | `.prettierrc.json` | Formatting |
| `ci-github-actions.yml` | `.github/workflows/ci.yml` | CI on GitHub Actions |
| `ci-azure-devops.yml` | `azure-pipelines.yml` | CI on Azure DevOps |

## Dev dependencies (list and get a yes before installing)
`eslint`, `@eslint/js`, `typescript-eslint`, `globals`, `eslint-plugin-react-hooks`, `eslint-plugin-jsx-a11y`, `eslint-config-prettier`, `prettier`, `vitest`, `@vitest/coverage-v8`, `jsdom`, `@testing-library/react`, `@testing-library/user-event`, `@testing-library/jest-dom`, `husky`, `lint-staged`.

## `package.json` changes (merge, show the diff)
```json
{
  "scripts": {
    "build": "tsc -b && vite build",
    "lint": "eslint .",
    "format": "prettier --write .",
    "format:check": "prettier --check .",
    "test": "vitest run",
    "test:ci": "vitest run --coverage --coverage.reporter=cobertura --coverage.reporter=text --reporter=default --reporter=junit --outputFile.junit=junit.xml",
    "prepare": "husky"
  },
  "lint-staged": {
    "*.{ts,tsx}": ["eslint --fix", "prettier --write"],
    "*.{css,json,md}": "prettier --write"
  }
}
```

## Test setup
In `vite.config.ts` add `test: { environment: 'jsdom', setupFiles: './src/test/setup.ts' }`, and in `src/test/setup.ts` import `@testing-library/jest-dom/vitest`.

## Pre-commit hook
`npm install` runs `prepare`, which installs Husky. Create `.husky/pre-commit` containing `npx lint-staged`.

## Folder layout
```
src/components/   # reusable presentational components, each with Component.test.tsx
src/features/     # feature folders (screens, hooks, state) by business area
src/lib/          # API client, utilities
src/test/         # test setup and helpers
```

## Adjust before copying
- Node version (20) and package manager, as in the node-ts template.
- If the project uses Next.js, keep `next lint` conventions and only add Prettier, hooks and CI.
