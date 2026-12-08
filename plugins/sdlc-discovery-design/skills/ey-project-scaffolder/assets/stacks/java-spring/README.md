# Stack template: Java / Spring Boot

Tooling for a Spring Boot service built with Maven (Gradle notes at the end). Generate the app skeleton with Spring Initializr first; this template adds the tooling around it.

## What is created
| File in this folder | Goes to | Purpose |
|---|---|---|
| `.editorconfig` | `.editorconfig` | Indentation, line endings, charset |
| `checkstyle.xml` | `config/checkstyle/checkstyle.xml` | Static checks: naming, imports, size, complexity |
| `ci-github-actions.yml` | `.github/workflows/ci.yml` | CI on GitHub Actions |
| `ci-azure-devops.yml` | `azure-pipelines.yml` | CI on Azure DevOps |

## Changes to `pom.xml` (merge, show the diff)
- **Spotless** (formatting) with google-java-format, bound to `verify` as a check:
  ```xml
  <plugin>
    <groupId>com.diffplug.spotless</groupId>
    <artifactId>spotless-maven-plugin</artifactId>
    <version><!-- latest 2.x --></version>
    <configuration>
      <java><googleJavaFormat/><removeUnusedImports/></java>
    </configuration>
    <executions><execution><goals><goal>check</goal></goals></execution></executions>
  </plugin>
  ```
  Fix locally with `./mvnw spotless:apply`.
- **Checkstyle** (`maven-checkstyle-plugin`) with `<configLocation>config/checkstyle/checkstyle.xml</configLocation>`, `<failOnViolation>true</failOnViolation>` and a `check` goal in the `verify` phase.
- **JaCoCo** (`jacoco-maven-plugin`): `prepare-agent` plus `report` in `verify`, and a `check` rule with the profile's coverage threshold (default 0.80 line coverage).
- Tests: JUnit 5 and AssertJ come with `spring-boot-starter-test`. Add Testcontainers only if integration tests need a real database.

## Folder layout
```
src/main/java/<base-package>/{api,service,domain,repository,config}/
src/main/resources/application.yml
src/test/java/<base-package>/...
config/checkstyle/checkstyle.xml
```

## Pre-commit hook
Java has no standard hook manager. Either use the `pre-commit` framework with a local hook running `./mvnw -q spotless:check checkstyle:check`, or rely on CI. Say which in the summary.

## Adjust before copying
- Java version (21 in the CI templates) to match `maven.compiler.release` or `java.version`.
- Main branch name in the CI triggers.

## Gradle
Use the `com.diffplug.spotless`, `checkstyle` and `jacoco` plugins with the same config file, and replace `./mvnw -B verify` with `./gradlew build`.
