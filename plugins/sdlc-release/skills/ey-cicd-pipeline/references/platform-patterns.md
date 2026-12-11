# Platform patterns

Minimal, hardened starting points. Adapt names, commands and environments to the repository; keep the repo's existing job names so required status checks still match. Replace `<sha>` with the full commit SHA of the release you have checked.

## GitHub Actions

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@<sha>        # vX.Y.Z
      - uses: actions/setup-node@<sha>      # vX.Y.Z
        with: { node-version: 20, cache: npm }
      - run: npm ci
      - run: npm test -- --coverage
      - uses: actions/upload-artifact@<sha> # vX.Y.Z
        with: { name: app, path: dist/, retention-days: 14 }
  deploy-prod:
    needs: build
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    environment: production          # required reviewers set in repo settings
    permissions:
      contents: read
      id-token: write                # OIDC to the cloud, no stored keys
    concurrency: deploy-production
    steps:
      - uses: actions/download-artifact@<sha>
        with: { name: app }
      # cloud login action using OIDC, then the deploy command
```

## Azure DevOps

```yaml
trigger: { branches: { include: [main] } }
stages:
  - stage: Build
    jobs:
      - job: build
        timeoutInMinutes: 20
        steps:
          - task: Cache@2
            inputs: { key: 'maven | "$(Agent.OS)" | **/pom.xml', path: $(Pipeline.Workspace)/.m2 }
          - script: mvn -B --no-transfer-progress verify
          - publish: target/app.jar
            artifact: app
  - stage: Prod
    dependsOn: Build
    condition: and(succeeded(), eq(variables['Build.SourceBranch'], 'refs/heads/main'))
    jobs:
      - deployment: deploy
        environment: production     # approvals and checks configured on the environment
        strategy: { runOnce: { deploy: { steps: [ ] } } }
```
Use a service connection with workload identity federation, not a client secret.

## GitLab CI

```yaml
stages: [build, test, deploy]
default:
  interruptible: true
  timeout: 20m
build:
  stage: build
  image: node:20@sha256:<digest>
  cache: { key: { files: [package-lock.json] }, paths: [.npm/] }
  script: [npm ci --cache .npm, npm run build]
  artifacts: { paths: [dist/], expire_in: 2 weeks }
deploy_prod:
  stage: deploy
  environment: { name: production }   # protected environment with approvals
  rules: [{ if: '$CI_COMMIT_BRANCH == "main"' }]
  id_tokens: { CLOUD_ID_TOKEN: { aud: <audience> } }
  resource_group: production
  script: [./deploy.sh]
```

## Jenkins (declarative)

```groovy
pipeline {
  agent { label 'linux' }
  options { timeout(time: 20, unit: 'MINUTES'); disableConcurrentBuilds() }
  stages {
    stage('Build') { steps { sh 'mvn -B verify' } }
    stage('Deploy prod') {
      when { branch 'main' }
      steps {
        input message: 'Deploy to production?', submitter: 'release-approvers'
        withCredentials([string(credentialsId: 'prod-deploy', variable: 'TOKEN')]) { sh './deploy.sh' }
      }
    }
  }
}
```
Pin shared libraries with `@Library('lib@<tag-or-sha>')`, never a moving branch.

## Salesforce DX
Validate with `sf project deploy validate --test-level RunLocalTests` on pull requests, authenticate with a JWT bearer flow whose key lives in the secret store, and quick-deploy the validated ID to production behind an approval.
