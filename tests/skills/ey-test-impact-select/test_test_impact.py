"""ey-test-impact-select: a polyglot fixture repo is copied to tmp_path, committed on main, then changed on a branch."""
import json
import shutil
import subprocess

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import call, git_commit, git_init, load_script, run_cli

S = load_script("ey-test-impact-select", "test_impact.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
HERE = ROOT / "tests/skills/ey-test-impact-select"


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "poly"
    shutil.copytree(HERE / "fixtures/poly", r)
    git_init(r)
    git_commit(r, "base")
    subprocess.run(["git", "checkout", "-q", "-b", "feature"], cwd=r, check=True)
    return r


def change(repo, *paths, delete=()):
    for p in paths:
        f = repo / p
        f.write_text(f.read_text() + "\n")
    for p in delete:
        (repo / p).unlink()
    git_commit(repo, "change")


def run(repo, *extra):
    r = call(S, "--path", repo, "--format", "json", "--quiet", *extra)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    jsonschema.validate(out, SCHEMA)
    return out


def selected(out):
    return {t["file"]: t["reason"] for t in out["artifacts"]["tests"]}


def cmds(out, scope="selected"):
    return [c["command"] for c in out["artifacts"]["commands"] if c["scope"] == scope]


def test_python_convention_and_import_chain(repo):
    change(repo, "app/calc.py")
    out = run(repo)
    assert selected(out) == {"tests/test_calc.py": "convention", "tests/test_service.py": "import"}
    chain = next(t["chain"] for t in out["artifacts"]["tests"] if t["file"] == "tests/test_service.py")
    assert chain == ["app/calc.py", "app/service.py", "tests/test_service.py"]  # relative import resolved
    assert out["summary"]["run_all"] is False and out["summary"]["confidence"] == "high"
    assert cmds(out) == ["pytest tests/test_calc.py tests/test_service.py"] and not cmds(out, "all")
    assert out["findings"] == []


def test_unmapped_source_falls_back_to_run_all(repo):
    change(repo, "app/orphan.py")
    out = run(repo)
    assert [f["rule"] for f in out["findings"]] == ["EY-TIS-001"]
    assert out["summary"]["run_all"] is True and out["summary"]["confidence"] == "low"
    assert set(cmds(out, "all")) == {"pytest", "npx jest", "mvn test",
                                     "sf apex run test --test-level RunLocalTests --wait 30"}


def test_build_file_change_falls_back(repo):
    change(repo, "pyproject.toml")
    out = run(repo)
    assert [f["rule"] for f in out["findings"]] == ["EY-TIS-002"] and out["summary"]["run_all"]
    assert "pyproject.toml changed" in out["summary"]["run_all_reasons"][0]


def test_docs_only_change_needs_nothing(repo):
    change(repo, "README.md")
    out = run(repo)
    assert out["findings"] == [] and out["artifacts"]["tests"] == [] and not out["summary"]["run_all"]
    assert out["artifacts"]["changed_files"] == [{"file": "README.md", "kind": "doc", "tests": []}]


def test_other_non_code_file_falls_back(repo):
    (repo / "app/settings.yaml").write_text("a: 1\n")
    git_commit(repo, "add config")
    out = run(repo)
    assert [f["rule"] for f in out["findings"]] == ["EY-TIS-002"]


def test_typescript_convention_and_import_chain(repo):
    change(repo, "web/src/format.ts")
    out = run(repo)
    assert selected(out) == {"web/src/format.test.ts": "convention", "web/src/App.spec.tsx": "import"}
    assert cmds(out) == ["npx jest --runTestsByPath web/src/App.spec.tsx web/src/format.test.ts"]


def test_vitest_detected_from_package_json(repo):
    (repo / "package.json").write_text('{"devDependencies": {"vitest": "^1.0.0"}}')
    git_commit(repo, "vitest")
    subprocess.run(["git", "checkout", "-q", "-b", "f2"], cwd=repo, check=True)
    change(repo, "web/src/Button.tsx")
    out = run(repo, "--base", "feature")
    assert cmds(out) == ["npx vitest run web/src/App.spec.tsx"]


def test_java_import_and_same_package_chain(repo):
    change(repo, "src/main/java/com/ex/util/Money.java")
    out = run(repo)
    t = out["artifacts"]["tests"][0]
    assert t["chain"] == ["src/main/java/com/ex/util/Money.java", "src/main/java/com/ex/Order.java",
                          "src/main/java/com/ex/OrderService.java", "src/test/java/com/ex/OrderServiceTest.java"]
    assert cmds(out) == ["mvn test -Dtest=OrderServiceTest -Dsurefire.failIfNoSpecifiedTests=false"]


def test_apex_conventions_names_and_meta_sidecar(repo):
    c = "force-app/main/default/classes/"
    change(repo, c + "Util.cls", c + "Helper.cls-meta.xml")
    out = run(repo)
    assert selected(out) == {c + "AcctTest.cls": "import", c + "Helper_Test.cls": "convention"}
    assert cmds(out) == ["sf apex run test --class-names AcctTest --class-names Helper_Test --wait 30"]


def test_changed_and_deleted_tests(repo):
    change(repo, "tests/test_calc.py", "force-app/main/default/classes/SmokeChecks.cls",
           delete=["tests/test_service.py"])
    out = run(repo)
    assert selected(out) == {"tests/test_calc.py": "changed",
                             "force-app/main/default/classes/SmokeChecks.cls": "changed"}  # @IsTest detected
    kinds = {c["file"]: c["kind"] for c in out["artifacts"]["changed_files"]}
    assert kinds["tests/test_service.py"] == "test"


def test_explicit_runner_gradle(repo):
    (repo / "gradlew").write_text("#!/bin/sh\n")
    change(repo, "src/main/java/com/ex/Order.java", "app/calc.py")
    out = run(repo, "--runner", "gradle")
    assert cmds(out) == ["./gradlew test --tests OrderServiceTest"]
    assert out["artifacts"]["tests_without_runner"] == ["tests/test_calc.py", "tests/test_service.py"]


def test_include_exclude(repo):
    change(repo, "app/orphan.py", "app/calc.py")
    assert run(repo, "--exclude", "app/orphan.py")["summary"]["run_all"] is False
    assert run(repo, "--include", "app/orphan.py")["summary"]["changed_files"] == 1


def test_markdown_lists_tests_and_commands(repo):
    change(repo, "app/calc.py", "app/orphan.py")
    md = call(S, "--path", repo).stdout
    assert md.startswith("# Test impact selection") and "Confidence: LOW" in md
    assert "| `tests/test_service.py` | import chain: app/calc.py <- app/service.py <- tests/test_service.py |" in md
    assert "convention: app/calc.py -> tests/test_calc.py" in md and "## Commands" in md
    assert call(S, "--path", repo, "--fail-on", "medium").returncode == 1
    assert call(S, "--path", repo, "--fail-on", "high").returncode == 0


def test_low_confidence_reason_truncation(repo):
    for i in range(5):
        (repo / f"app/extra{i}.py").write_text("x = 1\n")
    git_commit(repo, "extras")
    assert "(+2 more)" in call(S, "--path", repo).stdout


def test_errors_and_missing_git(repo, tmp_path, monkeypatch):
    assert call(S, "--path", repo, "--base", "no-such-ref").returncode == 2
    plain = tmp_path / "plain"
    plain.mkdir()
    assert call(S, "--path", plain).returncode == 2
    assert call(S, "--path", tmp_path / "missing").returncode == 2
    assert call(S, "--path", repo, "--runner", "ant").returncode == 2
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert call(S, "--path", repo).returncode == 3


def test_helpers():
    assert S.convention_names("a/foo.py") == {"test_foo.py", "foo_test.py"}
    assert "FooTest.java" in S.convention_names("Foo.java") and "x.spec.tsx" in S.convention_names("x.ts")
    assert S.convention_names("Foo.cls") == {"FooTest.cls", "Foo_Test.cls", "FooTests.cls"}
    assert S.convention_names("x.yaml") == set()
    assert S.command("gradle", [], ROOT) == "gradle test"
    assert S.command("vitest", [], ROOT) == "npx vitest run"
    assert S.command("pytest", ["t/a b.py"], ROOT) == "pytest 't/a b.py'"


def test_import_resolution_edge_cases(tmp_path):
    files = {
        "pkg/__init__.py": "", "pkg/sub/__init__.py": "", "pkg/sub/a.py": "from .. import b\nimport pkg.c\n",
        "pkg/b.py": "", "pkg/c.py": "", "pkg/bad.py": "def (:\n",
        "tests/test_a.py": "from pkg.sub import a\n",
        "w/lib.ts": "", "w/idx/index.ts": "", "w/use.test.ts": "import x from './lib.js'\nrequire('./idx')\n"
                                                              "import 'react'\n",
        "j/p/Util.java": "package p;\npublic class Util {}\n",
        "j/p/Calc.java": "package p;\npublic class Calc { static int K = 1; }\n",
        "j/q/UseTest.java": "package q;\nimport p.*;\nimport static p.Calc.K;\nclass UseTest {}\n",
    }
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text)
    repo = S.Repo(tmp_path, sorted(files))
    assert set(repo.tests_for("pkg/b.py")) == {"tests/test_a.py"}  # from .. import b (level 2)
    assert set(repo.tests_for("pkg/c.py")) == {"tests/test_a.py"}
    assert set(repo.tests_for("w/lib.ts")) == {"w/use.test.ts"} == set(repo.tests_for("w/idx/index.ts"))
    assert set(repo.tests_for("j/p/Util.java")) == {"j/q/UseTest.java"}  # wildcard import
    assert repo.tests_for("j/p/Calc.java")["j/q/UseTest.java"]["reason"] == "import"  # static import


def test_help():
    r = run_cli("ey-test-impact-select", "test_impact.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "exit codes:" in r.stdout


def test_golden_sample(repo, monkeypatch):
    change(repo, "app/calc.py", "web/src/format.ts", "app/orphan.py")
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.chdir(repo)
    got = json.loads(call(S, "--path", ".", "--format", "json").stdout)
    golden = HERE / "golden/sample.json"
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(got, indent=2, ensure_ascii=False) + "\n")
    assert got == json.loads(golden.read_text())
