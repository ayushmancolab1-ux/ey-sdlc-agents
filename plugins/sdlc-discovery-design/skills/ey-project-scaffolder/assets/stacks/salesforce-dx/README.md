# Stack template: Salesforce DX (Apex + LWC)

Tooling for a source-format Salesforce DX project created with `sf project generate`. Adds editor settings, `.forceignore`, Prettier for Apex and LWC, ESLint for LWC, a PMD ruleset for Apex, and CI that runs static checks and LWC Jest tests. CI never deploys.

## What is created
| File in this folder | Goes to | Purpose |
|---|---|---|
| `.editorconfig` | `.editorconfig` | Indentation and line endings (Prettier reads it too) |
| `.forceignore` | `.forceignore` (merge with the generated one) | Keeps tooling files out of deploys and retrievals |
| `.prettierrc.json` | `.prettierrc.json` | Prettier with the Apex and XML plugins and the LWC template parser |
| `.eslintrc.json` | `force-app/main/default/lwc/.eslintrc.json` | LWC recommended rules |
| `pmd-ruleset.xml` | `config/pmd-ruleset.xml` | Apex security, governor-limit, test-quality and design rules (PMD 7 rule names) |
| `ci-github-actions.yml` | `.github/workflows/ci.yml` | CI on GitHub Actions |
| `ci-azure-devops.yml` | `azure-pipelines.yml` | CI on Azure DevOps |

## Dev dependencies (list and get a yes before installing)
`@salesforce/eslint-config-lwc`, `@lwc/eslint-plugin-lwc`, `@salesforce/eslint-plugin-lightning`, `eslint-plugin-import`, `eslint-plugin-jest`, `@salesforce/sfdx-lwc-jest`, `prettier`, `prettier-plugin-apex`, `@prettier/plugin-xml`, `husky`, `lint-staged`. Most are already in the `sf project generate` package.json.

## `package.json` scripts (the generator's names; merge, show the diff)
```json
{
  "scripts": {
    "lint": "eslint **/{aura,lwc}/**/*.js",
    "test:unit": "sfdx-lwc-jest",
    "test:unit:coverage": "sfdx-lwc-jest --coverage",
    "prettier": "prettier --write \"**/*.{cls,cmp,component,css,html,js,json,md,page,trigger,xml,yaml,yml}\"",
    "prettier:verify": "prettier --check \"**/*.{cls,cmp,component,css,html,js,json,md,page,trigger,xml,yaml,yml}\"",
    "prepare": "husky"
  },
  "lint-staged": {
    "**/*.{cls,cmp,component,css,html,js,json,md,page,trigger,xml,yaml,yml}": "prettier --write",
    "**/{aura,lwc}/**/*.js": "eslint"
  }
}
```
If the project was generated with ESLint 9 and an `eslint.config.js`, keep that file, make sure it includes the LWC recommended config, and skip `.eslintrc.json`.

## Apex static analysis
- Locally and in CI: Salesforce Code Analyzer (`sf plugins install code-analyzer`, then `sf code-analyzer run`). CI fails on High or Critical violations (`--severity-threshold 2`). Flags differ between major versions, so check `sf code-analyzer run --help` for the installed one.
- `config/pmd-ruleset.xml` can be run with the PMD CLI (`pmd check --dir force-app --rulesets config/pmd-ruleset.xml`) or registered as a custom ruleset in the Code Analyzer config.
- If the **ey-apex-static-scan** toolkit skill is installed, it covers the same risks with EY rule IDs.

## Pre-commit hook
`npm install` runs `prepare`, which installs Husky. Create `.husky/pre-commit` containing `npx lint-staged`.

## Not included on purpose
- No org authentication or deploy step. Validation deploys need an org credential held in the CI secret store and are prepared by **ey-salesforce-deployment**; never commit an auth URL or access token.

## Adjust before copying
- `sourceApiVersion` in `sfdx-project.json` to `stack.salesforce.api_version` from the profile.
- Package directories if the project has more than `force-app`.
