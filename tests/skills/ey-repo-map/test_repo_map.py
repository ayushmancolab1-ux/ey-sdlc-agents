"""ey-repo-map: languages, tree, entry points, commands, frameworks, module graph, findings and outputs."""
import json
import shutil
from pathlib import Path

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import SAMPLES, call, load_script, run_cli

S = load_script("ey-repo-map", "repo_map.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
POLY = Path(__file__).parent / "fixtures" / "poly"


def make(root: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    return root


def report(path, *extra):
    r = call(S, "--path", path, "--format", "json", "--quiet", *extra)
    assert r.returncode == 0, r.stderr
    rep = json.loads(r.stdout)
    jsonschema.validate(rep, SCHEMA)
    return rep


@pytest.fixture
def poly(tmp_path):
    dest = tmp_path / "poly"
    shutil.copytree(POLY, dest)
    return dest


# ---------------------------------------------------------------- languages and tree

def test_language_breakdown_counts_files_and_lines(tmp_path):
    make(tmp_path, {"a.py": "x = 1\ny = 2\n", "b.py": "z = 3", "c.ts": "let a = 1;\n", "blob.bin": "x",
                    "Dockerfile": "FROM x\n"})
    (tmp_path / "img.png").write_bytes(b"\0\1\2")
    (tmp_path / "huge.json").write_text("x" * (S.MAX_BYTES + 1))
    langs = {x["language"]: (x["files"], x["lines"]) for x in report(tmp_path)["artifacts"]["languages"]}
    assert langs == {"Python": (2, 3), "TypeScript": (1, 1), "Dockerfile": (1, 1)}


def test_tree_respects_depth():
    t = S.tree(["a/b/c/d/e.txt", "a/x.txt", "top.txt"], 2)
    assert t == [{"path": "a", "depth": 1, "files": 2}, {"path": "a/b", "depth": 2, "files": 1}]


# ---------------------------------------------------------------- entry points

@pytest.mark.parametrize("rel,text,kind", [
    ("App.java", "@SpringBootApplication\npublic class App {}", "spring-boot-application"),
    ("App.kt", "@SpringBootApplication\nclass App", "spring-boot-application"),
    ("Main.java", "class M { public static void main(String[] a) {} }", "java-main"),
    ("Main.kt", "fun main() {}", "kotlin-main"),
    ("cli.py", "def f(): pass\nif __name__ == '__main__':\n    f()", "python-main"),
    ("Tool.cs", "class T { static async Task Main(string[] a) {} }", "dotnet-main"),
    ("main.go", "package main\nfunc main() {}", "go-main"),
    ("manage.py", "import os", "django-manage"),
    ("Program.cs", "var b = WebApplication.CreateBuilder(args);", "aspnet-program"),
    ("sfdx-project.json", '{"packageDirectories": [{"path": "force-app"}]}', "salesforce-dx-project"),
])
def test_entry_point_positive(rel, text, kind):
    assert [e["kind"] for e in S.entry_points({rel: text})] == [kind]


@pytest.mark.parametrize("rel,text", [
    ("Svc.java", "public class Svc { void main() {} }"),
    ("lib.py", "def main():\n    pass"),
    ("x.go", "func mainLoop() {}"),
    ("Lib.cs", "class L { void Run() {} }"),
])
def test_entry_point_negative(rel, text):
    assert S.entry_points({rel: text}) == []


def test_package_json_entries_and_bad_json():
    pj = json.dumps({"name": "t", "main": "index.js", "bin": "cli.js", "scripts": {"dev": "vite", "x": "y"}})
    kinds = [(e["kind"], e["detail"]) for e in S.entry_points({"package.json": pj})]
    assert kinds == [("npm-main", "index.js"), ("npm-bin", "t: cli.js"), ("npm-script", "dev: vite")]
    assert S.entry_points({"package.json": "{not json"}) == []
    assert S.entry_points({"package.json": "[]"}) == []


# ---------------------------------------------------------------- commands

def cmds(tmp_path, files):
    make(tmp_path, files)
    return [(c["tool"], c["kind"], c["command"], c["cwd"]) for c in report(tmp_path)["artifacts"]["commands"]]


def test_maven_wrapper_and_multimodule(tmp_path):
    got = cmds(tmp_path, {"pom.xml": "<project/>", "mvnw": "#!/bin/sh", "core/pom.xml": "<project/>"})
    assert got == [("maven", "build", "./mvnw -B package", "."), ("maven", "test", "./mvnw -B test", ".")]


def test_gradle(tmp_path):
    assert cmds(tmp_path, {"svc/build.gradle.kts": "plugins {}"}) == [
        ("gradle", "build", "gradle build", "svc"), ("gradle", "test", "gradle test", "svc")]
    assert ("gradle", "build", "./gradlew build", "svc") in cmds(tmp_path, {"svc/gradlew": "#!/bin/sh"})


def test_npm_scripts_and_package_managers(tmp_path):
    got = cmds(tmp_path, {"package.json": json.dumps({"scripts": {"test:e2e": "pw", "build": "b", "fmt": "p"}}),
                          "yarn.lock": "", "ui/package.json": json.dumps({"scripts": {"test": "jest"}}),
                          "ui/pnpm-lock.yaml": ""})
    assert ("yarn", "build", "yarn run build", ".") in got
    assert ("yarn", "test", "yarn run test:e2e", ".") in got
    assert ("yarn", "script", "yarn run fmt", ".") in got
    assert ("pnpm", "test", "pnpm test", "ui") in got


@pytest.mark.parametrize("files", [
    {"tests/test_a.py": "def test_x(): pass"},
    {"pkg/a_test.py": ""},
    {"pyproject.toml": "[tool.pytest.ini_options]\n"},
    {"setup.cfg": "[tool:pytest]\n"},
    {"tox.ini": "[pytest]\n"},
])
def test_pytest_positive(tmp_path, files):
    assert ("pytest", "test", "python -m pytest", ".") in cmds(tmp_path, files)


def test_pytest_negative(tmp_path):
    assert cmds(tmp_path, {"pyproject.toml": "[project]\nname='x'\n", "pkg/testing.py": ""}) == []


def test_dotnet_sln_and_csproj(tmp_path):
    assert cmds(tmp_path / "a", {"App.sln": "", "src/App.csproj": "<Project/>"}) == [
        ("dotnet", "build", "dotnet build App.sln", "."), ("dotnet", "test", "dotnet test App.sln", ".")]
    got = cmds(tmp_path / "b", {"src/App.csproj": "<Project/>",
                                "tests/App.Tests.csproj": '<PackageReference Include="xunit" />'})
    assert got == [("dotnet", "build", "dotnet build", "src"), ("dotnet", "build", "dotnet build", "tests"),
                   ("dotnet", "test", "dotnet test", "tests")]


def test_sf_commands_from_sample():
    got = [c["command"] for c in report(SAMPLES / "salesforce-dx")["artifacts"]["commands"]]
    assert got[0].startswith("sf project deploy validate --source-dir force-app")
    assert got[1].startswith("sf apex run test")


# ---------------------------------------------------------------- frameworks

@pytest.mark.parametrize("files,expected", [
    ({"pom.xml": "<groupId>org.springframework.boot</groupId>"}, "spring-boot"),
    ({"build.gradle": "id 'org.springframework.boot' version '3.2.0'"}, "spring-boot"),
    ({"package.json": '{"dependencies": {"react": "18"}}'}, "react"),
    ({"package.json": '{"dependencies": {"@angular/core": "17"}}'}, "angular"),
    ({"package.json": '{"dependencies": {"next": "14"}}'}, "next"),
    ({"package.json": '{"devDependencies": {"vue": "3"}}'}, "vue"),
    ({"package.json": '{"dependencies": {"express": "4"}}'}, "express"),
    ({"requirements.txt": "Django==4.2\n"}, "django"),
    ({"pyproject.toml": 'dependencies = ["flask>=3"]'}, "flask"),
    ({"requirements-dev.txt": "fastapi\n"}, "fastapi"),
    ({"Api.csproj": "<Project/>"}, ".net"),
    ({"sfdx-project.json": "{}"}, "salesforce-dx"),
])
def test_framework_positive(tmp_path, files, expected):
    make(tmp_path, files)
    assert expected in report(tmp_path)["summary"]["frameworks"]


@pytest.mark.parametrize("files", [
    {"pom.xml": "<groupId>org.apache.commons</groupId>"},
    {"package.json": '{"dependencies": {"preact": "10", "vue-router": "4"}}'},
    {"requirements.txt": "django-environ==0.11\nflask_cors\n"},
    {"src/app.py": "import flask"},
])
def test_framework_negative(tmp_path, files):
    make(tmp_path, files)
    assert report(tmp_path)["summary"]["frameworks"] == []


# ---------------------------------------------------------------- module graph

def edges(rep):
    return {(e["from"], e["to"]) for e in rep["artifacts"]["edges"]}


def test_poly_graph_modules_edges_and_cycles(poly):
    rep = report(poly)
    mods = {m["name"] for m in rep["artifacts"]["modules"]}
    j = "src/main/java/com/acme/shop"
    assert mods == {j, f"{j}/orders", f"{j}/billing", "web/src", "web/src/api", "web/src/util", "etl", "reports"}
    assert edges(rep) == {(j, f"{j}/orders"), (f"{j}/orders", f"{j}/billing"), (f"{j}/billing", f"{j}/orders"),
                          ("web/src", "web/src/api"), ("web/src/api", "web/src/util"),
                          ("etl", "reports"), ("reports", "etl")}
    cyc = sorted(f["modules"] for f in rep["findings"] if f["rule"] == "EY-MAP-001")
    assert cyc == [["etl", "reports"], [f"{j}/billing", f"{j}/orders"]]
    assert rep["summary"]["cycles"] == 2 and rep["artifacts"]["mermaid"].startswith("graph LR")


def test_no_cycle_negative():
    assert S.cycles(["a", "b", "c"], {("a", "b"): 1, ("b", "c"): 1}) == []
    assert S.cycles(["a", "b", "c"], {("a", "b"): 1, ("b", "c"): 1, ("c", "a"): 2}) == [["a", "b", "c"]]


def test_python_relative_and_package_imports(tmp_path):
    make(tmp_path, {"src/app/__init__.py": "from .api import routes\n", "src/app/api/__init__.py": "",
                    "src/app/api/routes.py": "from ..core.models import User\nfrom ...outside import x\n",
                    "src/app/core/__init__.py": "", "src/app/core/models.py": "import os, app.db.session\n",
                    "src/app/db/session.py": "from app.core import *\n"})
    rep = report(tmp_path)
    assert edges(rep) == {("src/app", "src/app/api"), ("src/app/api", "src/app/core"),
                          ("src/app/core", "src/app/db"), ("src/app/db", "src/app/core")}


def test_js_import_forms_and_unresolved(tmp_path):
    make(tmp_path, {"src/a/x.js": "import y from '../b/y';\nconst z = require('../c');\nimport('../d/w.mjs')\n"
                                  "import ext from 'lodash'; import n from '../nope';",
                    "src/b/y.jsx": "", "src/c/index.js": "", "src/d/w.mjs": ""})
    assert edges(report(tmp_path)) == {("src/a", "src/b"), ("src/a", "src/c"), ("src/a", "src/d")}


def test_max_nodes_caps_mermaid_but_json_keeps_all(poly):
    rep = report(poly, "--max-nodes", "2")
    a = rep["artifacts"]
    assert a["truncated"] and sum(m["in_graph"] for m in a["modules"]) == 2 and len(a["modules"]) == 8
    assert a["mermaid"].count('["') == 2 and len(a["edges"]) == 7
    md = call(S, "--path", poly, "--max-nodes", "2").stdout
    assert "Showing the 2 largest of 8 modules" in md


def test_loose_root_files_and_non_code_are_not_modules(tmp_path):
    make(tmp_path, {"setup.py": "import pkg", "pkg/__init__.py": "", "docs/readme.md": "# x",
                    "src/main/resources/static/app.js": "import a from './b'"})
    assert [m["name"] for m in report(tmp_path)["artifacts"]["modules"]] == ["pkg"]


def test_mermaid_quotes_escaped():
    assert S.mermaid(['a"b'], {}) == 'graph LR\n  m0["a#quot;b"]'


# ---------------------------------------------------------------- findings, outputs and exit codes

def test_no_test_command_finding(tmp_path):
    assert report(tmp_path)["findings"] == []  # empty repository: nothing to say
    make(tmp_path, {"app.py": "print(1)"})
    assert [f["rule"] for f in report(tmp_path)["findings"]] == ["EY-MAP-002"]
    make(tmp_path, {"test_app.py": ""})
    assert report(tmp_path)["findings"] == []


def test_markdown_sections(poly):
    md = call(S, "--path", poly).stdout
    for h in ("# Repository map", "## Languages", "## Structure (depth 3)", "## Entry points",
              "## Build and test commands", "## Frameworks", "## Module dependencies", "```mermaid"):
        assert h in md
    assert "| low | EY-MAP-001 |" in md


def test_markdown_empty_repo_and_tree_cap(tmp_path):
    md = call(S, "--path", tmp_path).stdout
    assert "- none detected" in md and "No internal modules detected." in md
    make(tmp_path, {f"d{i:03}/f.txt": "" for i in range(160)})
    md = call(S, "--path", tmp_path, "--depth", "1").stdout
    assert "10 more directories" in md


def test_save_writes_repo_map_and_report(poly, deterministic):
    assert call(S, "--path", poly, "--save", "--quiet").returncode == 0
    assert (poly / "docs/sdlc/REPO_MAP.md").read_text().startswith("# Repository map")
    assert (poly / ".ey-agents/reports/ey-repo-map/20231114-2213.md").is_file()
    (poly / ".ey-agents/profile.yaml").write_text("paths:\n  docs: handbook\n")
    call(S, "--path", poly, "--save", "--format", "json", "--quiet")
    assert (poly / "handbook/REPO_MAP.md").is_file()
    # the saved map and reports are not mapped as part of the repository on the next run
    assert not any(f["file"].startswith(".ey-agents") for f in report(poly)["artifacts"]["entry_points"])


def test_sarif_and_output_file(poly, tmp_path):
    out = tmp_path / "out" / "map.sarif"
    assert call(S, "--path", poly, "--format", "sarif", "--output", out).returncode == 0
    sarif = json.loads(out.read_text())
    assert sarif["version"] == "2.1.0" and sarif["runs"][0]["results"][0]["ruleId"] == "EY-MAP-001"


def test_exit_codes(poly, tmp_path):
    assert call(S, "--path", poly, "--fail-on", "low").returncode == 1
    assert call(S, "--path", poly, "--fail-on", "medium").returncode == 0
    assert call(S, "--path", tmp_path / "missing").returncode == 2
    assert call(S, "--path", poly, "--depth", "0").returncode == 2
    assert call(S, "--path", poly, "--max-nodes", "0").returncode == 2
    assert call(S, "--path", poly, "--format", "xml").returncode == 2


def test_include_glob_and_posix_output(poly):
    rep = report(poly, "--include", "web/**")
    assert rep["summary"]["files"] == 4
    assert all("\\" not in m["name"] for m in rep["artifacts"]["modules"])


def test_help_and_cli():
    r = run_cli("ey-repo-map", "repo_map.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "--max-nodes" in r.stdout and "exit codes" in r.stdout
    r = run_cli("ey-repo-map", "repo_map.py", "--path", SAMPLES / "ts-react", "--format", "json")
    assert r.returncode == 0 and json.loads(r.stdout)["summary"]["frameworks"] == ["react"]


def test_golden_sample(poly, monkeypatch, deterministic):
    golden = ROOT / "tests/skills/ey-repo-map/golden/sample.json"
    monkeypatch.chdir(poly)
    rep = json.loads(call(S, "--path", ".", "--format", "json").stdout)
    if not golden.exists():  # first run writes it; review before committing
        golden.parent.mkdir(exist_ok=True)
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
