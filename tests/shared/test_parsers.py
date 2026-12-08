import json

import _ey_parsers as P


def w(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return rel


def names(comps):
    return {(c["ecosystem"], c["name"], c["version"]) for c in comps}


def test_purls():
    assert P.purl("npm", "@angular/core", "17.0.0") == "pkg:npm/%40angular/core@17.0.0"
    assert P.purl("npm", "lodash", "4.17.21") == "pkg:npm/lodash@4.17.21"
    assert P.purl("PyPI", "Django_REST.framework", "3.0") == "pkg:pypi/django-rest-framework@3.0"
    assert P.purl("Maven", "org.x:y", "1") == "pkg:maven/org.x/y@1"
    assert P.purl("NuGet", "Newtonsoft.Json", None) == "pkg:nuget/Newtonsoft.Json"
    assert P.purl("Go", "github.com/a/b", "v1.0.0") == "pkg:golang/github.com/a/b@v1.0.0"
    assert P.purl("cargo", "x", "1") == "pkg:generic/x@1"


def test_npm_lock_v3_supersedes_package_json(tmp_path):
    w(tmp_path, "package.json", json.dumps({"dependencies": {"lodash": "^4.17.0"}, "devDependencies": {"jest": "29"}}))
    w(
        tmp_path,
        "package-lock.json",
        json.dumps(
            {
                "lockfileVersion": 3,
                "packages": {
                    "": {"name": "app"},
                    "node_modules/lodash": {"version": "4.17.21", "license": "MIT"},
                    "node_modules/jest": {"version": "29.7.0", "dev": True},
                    "node_modules/@scope/pkg": {"version": "1.0.0", "optional": True},
                    "node_modules/linked": {"link": True},
                },
            }
        ),
    )
    comps, used, errs = P.collect_components(tmp_path, ["package.json", "package-lock.json"])
    assert used == ["package-lock.json"] and not errs
    by = {c["name"]: c for c in comps}
    assert by["lodash"]["direct"] and by["lodash"]["license"] == "MIT" and by["jest"]["scope"] == "dev"
    assert by["@scope/pkg"]["scope"] == "optional"


def test_npm_lock_v1_and_manifest_ranges(tmp_path):
    w(
        tmp_path,
        "a/package-lock.json",
        json.dumps(
            {
                "lockfileVersion": 1,
                "dependencies": {"x": {"version": "1.0.0", "dependencies": {"y": {"version": "2.0.0", "dev": True}}}},
            }
        ),
    )
    w(
        tmp_path,
        "b/package.json",
        json.dumps({"dependencies": {"react": "^18.2.0"}, "peerDependencies": {"p": "1.0.0"}}),
    )
    comps, used, _ = P.collect_components(tmp_path, ["a/package-lock.json", "b/package.json"])
    assert ("npm", "y", "2.0.0") in names(comps)
    react = next(c for c in comps if c["name"] == "react")
    assert react["pinned"] is False and react["purl"] == "pkg:npm/react"


def test_yarn_and_pnpm(tmp_path):
    w(
        tmp_path,
        "y/yarn.lock",
        '# yarn\n\n"@babel/core@^7.0.0", "@babel/core@^7.1":\n  version "7.23.0"\n\n'
        'lodash@^4.17.0:\n  version "4.17.21"\n\n__metadata:\n  version: 6\n',
    )
    w(
        tmp_path,
        "p/pnpm-lock.yaml",
        "lockfileVersion: '9.0'\nimporters:\n  .: {}\npackages:\n"
        "  '@types/node@20.1.0':\n    resolution: {}\n  /express@4.18.2:\n    resolution: {}\nsnapshots: {}\n",
    )
    comps, _, _ = P.collect_components(tmp_path, ["y/yarn.lock", "p/pnpm-lock.yaml"])
    n = names(comps)
    assert {
        ("npm", "@babel/core", "7.23.0"),
        ("npm", "lodash", "4.17.21"),
        ("npm", "@types/node", "20.1.0"),
        ("npm", "express", "4.18.2"),
    } <= n


def test_python_sources(tmp_path):
    w(
        tmp_path,
        "requirements.txt",
        "# c\nrequests==2.31.0\nflask>=2.0  # ranged\n-r other.txt\nnumpy\npkg[extra]==1.2; python_version>'3'\n",
    )
    w(tmp_path, "requirements-dev.txt", "pytest==8.0.0\n")
    w(
        tmp_path,
        "poetry/poetry.lock",
        '[[package]]\nname = "rich"\nversion = "13.0.0"\ncategory = "dev"\n\n'
        '[[package]]\nname = "click"\nversion = "8.1.7"\n',
    )
    w(tmp_path, "poetry/pyproject.toml", 'dependencies = ["ignored==1"]\n')
    w(
        tmp_path,
        "pipenv/Pipfile.lock",
        json.dumps({"default": {"six": {"version": "==1.16.0"}}, "develop": {"black": {"version": "==24.1.0"}}}),
    )
    w(tmp_path, "proj/pyproject.toml", '[project]\nname="x"\ndependencies = [\n  "httpx==0.27.0",\n  "attrs>=23",\n]\n')
    w(tmp_path, "empty/pyproject.toml", "[tool.ruff]\n")
    files = [
        "requirements.txt",
        "requirements-dev.txt",
        "poetry/poetry.lock",
        "poetry/pyproject.toml",
        "pipenv/Pipfile.lock",
        "proj/pyproject.toml",
        "empty/pyproject.toml",
    ]
    comps, used, _ = P.collect_components(tmp_path, files)
    n = names(comps)
    assert ("PyPI", "requests", "2.31.0") in n and ("PyPI", "flask", ">=2.0") in n and ("PyPI", "numpy", None) in n
    assert ("PyPI", "rich", "13.0.0") in n and ("PyPI", "six", "1.16.0") in n and ("PyPI", "httpx", "0.27.0") in n
    assert "poetry/pyproject.toml" not in used
    assert next(c for c in comps if c["name"] == "pytest")["scope"] == "dev"


def test_maven_gradle(tmp_path):
    w(
        tmp_path,
        "pom.xml",
        """<project xmlns="http://maven.apache.org/POM/4.0.0"><version>1.0</version>
      <properties><spring.version>6.1.0</spring.version></properties><dependencies>
      <dependency><groupId>org.springframework</groupId><artifactId>spring-core</artifactId>
      <version>${spring.version}</version></dependency>
      <dependency><groupId>junit</groupId><artifactId>junit</artifactId><version>4.13.2</version><scope>test</scope></dependency>
      <dependency><groupId>x</groupId><artifactId>prov</artifactId><version>1</version><scope>provided</scope></dependency>
      <dependency><artifactId>nogroup</artifactId></dependency></dependencies></project>""",
    )
    w(tmp_path, "bad/pom.xml", "<project><unclosed></project>")
    w(
        tmp_path,
        "g/build.gradle",
        "dependencies {\n  implementation 'com.google.guava:guava:33.0.0-jre'\n"
        '  testImplementation("org.junit.jupiter:junit-jupiter:5.10.1")\n}\n',
    )
    w(
        tmp_path,
        "l/gradle.lockfile",
        "# comment\ncom.a:b:1.0=compileClasspath\norg.t:t:2.0=testCompileClasspath\nempty=\n",
    )
    comps, _, _ = P.collect_components(tmp_path, ["pom.xml", "bad/pom.xml", "g/build.gradle", "l/gradle.lockfile"])
    by = {c["name"]: c for c in comps}
    assert by["org.springframework:spring-core"]["version"] == "6.1.0"
    assert by["junit:junit"]["scope"] == "dev" and by["x:prov"]["scope"] == "optional"
    assert by["com.google.guava:guava"]["version"] == "33.0.0-jre"
    assert by["org.junit.jupiter:junit-jupiter"]["scope"] == "dev" and by["org.t:t"]["scope"] == "dev"


def test_nuget_and_go(tmp_path):
    w(
        tmp_path,
        "n/App.csproj",
        '<Project><ItemGroup><PackageReference Include="Serilog" Version="3.1.1" />'
        '<PackageReference Include="Polly"><Version>8.2.0</Version></PackageReference></ItemGroup></Project>',
    )
    w(tmp_path, "m/App.csproj", '<Project><ItemGroup><PackageReference Include="X" Version="1"/></ItemGroup></Project>')
    w(
        tmp_path,
        "m/packages.lock.json",
        json.dumps(
            {
                "dependencies": {
                    "net8.0": {
                        "Serilog": {"type": "Direct", "resolved": "3.1.1"},
                        "Dep": {"type": "Transitive", "resolved": "1.0.0"},
                        "Proj": {"type": "Project"},
                    },
                    "net6.0": {"Serilog": {"type": "Direct", "resolved": "3.1.1"}},
                }
            }
        ),
    )
    w(tmp_path, "bad/B.csproj", "<Project>")
    w(
        tmp_path,
        "go/go.mod",
        "module x\n\nrequire (\n\tgithub.com/a/b v1.2.0\n\tgolang.org/x/text v0.14.0 // indirect\n)\n"
        "require github.com/c/d v0.1.0\n",
    )
    w(
        tmp_path,
        "go/go.sum",
        "github.com/a/b v1.2.0 h1:x=\ngithub.com/a/b v1.2.0/go.mod h1:y=\ngolang.org/x/text v0.14.0 h1:z=\n",
    )
    w(tmp_path, "gomod/go.mod", "module y\nrequire github.com/e/f v2.0.0\n")
    files = [
        "n/App.csproj",
        "m/App.csproj",
        "m/packages.lock.json",
        "bad/B.csproj",
        "go/go.mod",
        "go/go.sum",
        "gomod/go.mod",
    ]
    comps, used, _ = P.collect_components(tmp_path, files)
    by = {c["name"]: c for c in comps}
    assert by["Polly"]["version"] == "8.2.0" and "m/App.csproj" not in used
    assert by["Dep"]["direct"] is False
    assert by["github.com/a/b"]["direct"] and not by["golang.org/x/text"]["direct"]
    assert by["github.com/e/f"]["version"] == "v2.0.0"
    assert "_line" not in by["github.com/e/f"]


def test_parse_error_is_reported(tmp_path):
    w(tmp_path, "package-lock.json", "{not json")
    comps, used, errs = P.collect_components(tmp_path, ["package-lock.json", "README.md"])
    assert comps == [] and used == [] and errs and errs[0].startswith("package-lock.json")


def test_dedupe_merges_scope_and_direct(tmp_path):
    w(tmp_path, "a/requirements-dev.txt", "x==1.0\n")
    w(tmp_path, "b/requirements.txt", "x==1.0\n")
    comps, _, _ = P.collect_components(tmp_path, ["a/requirements-dev.txt", "b/requirements.txt"])
    assert len(comps) == 1 and comps[0]["scope"] == "runtime"
