"""ey-coverage-gap-report: one fixture per format, positive/negative per rule, diff coverage via a temp git repo."""
import json
import shutil

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import SAMPLES, call, git_commit, git_init, load_script, run_cli

S = load_script("ey-coverage-gap-report", "coverage_gaps.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
HERE = ROOT / "tests/skills/ey-coverage-gap-report"
FX = HERE / "fixtures"


def rep(*args):
    r = call(S, "--format", "json", "--quiet", *args)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    jsonschema.validate(out, SCHEMA)
    return out


def rules(report):
    return [(f["rule"], f["file"]) for f in report["findings"]]


@pytest.mark.parametrize("name,fmt,files", [
    ("cobertura.xml", "cobertura", 3), ("jacoco.xml", "jacoco", 1), ("lcov.info", "lcov", 2),
    ("coverage-summary.json", "istanbul-summary", 2), ("coverage-final.json", "istanbul-final", 1),
    ("apex.json", "apex", 2)])
def test_detects_each_format(name, fmt, files):
    r = rep("--path", FX, "--report", FX / name)
    assert r["summary"]["formats"] == [fmt] and r["summary"]["files"] == files


def test_unknown_format_missing_file_and_bad_input(tmp_path):
    assert call(S, "--path", FX, "--report", FX / "unknown.txt").returncode == 2
    assert call(S, "--path", FX, "--report", tmp_path / "nope.xml").returncode == 2
    assert call(S, "--path", FX).returncode == 2  # --report is required
    (tmp_path / "bad.xml").write_text("<coverage><unclosed></coverage>")
    (tmp_path / "bad.json").write_text("{not json")
    (tmp_path / "other.xml").write_text("<html/>")
    (tmp_path / "xxe.xml").write_text('<!DOCTYPE c [<!ENTITY x "y">]><coverage/>')
    for f in ("bad.xml", "bad.json", "other.xml", "xxe.xml"):
        assert call(S, "--path", tmp_path, "--report", tmp_path / f).returncode == 2, f
    assert call(S, "--path", FX, "--report", FX / "lcov.info", "--threshold", "120").returncode == 2


def test_file_rule_positive_and_negative():
    r = rep("--path", FX, "--report", FX / "cobertura.xml")
    files = {f["file"] for f in r["findings"] if f["rule"] == "EY-COV-001"}
    assert files == {"app/calc.py", "app/models.py"}  # app/util.py is fully covered
    calc = next(f for f in r["artifacts"]["files"] if f["file"] == "app/calc.py")
    assert calc["uncovered_ranges"] == ["5-6", "8"] and calc["pct"] == 50.0


def test_severity_high_when_far_below(tmp_path):
    (tmp_path / "z.info").write_text("SF:a.js\nDA:1,0\nDA:2,0\nDA:3,1\nend_of_record\n")
    r = rep("--path", tmp_path, "--report", tmp_path / "z.info")
    assert [f["severity"] for f in r["findings"] if f["rule"] == "EY-COV-001"] == ["high"]  # 33% < 80 / 2


def test_class_rule_only_for_multi_class_files():
    r = rep("--path", FX, "--report", FX / "cobertura.xml")
    cls = [f for f in r["findings"] if f["rule"] == "EY-COV-002"]
    assert [f["message"].split()[1] for f in cls] == ["Invoice"]  # calc.py has one class: no duplicate finding


def test_function_rule_positive_and_negative():
    for name, bad, good in [("cobertura.xml", "div", "add"), ("jacoco.xml", "cancel", "place"),
                            ("lcov.info", "formatDate", "formatPrice"), ("coverage-final.json", "onReset", "App")]:
        msgs = [f["message"] for f in rep("--path", FX, "--report", FX / name)["findings"] if f["rule"] == "EY-COV-003"]
        assert any(f" {bad} " in m for m in msgs) and not any(f" {good} " in m for m in msgs), name


def test_jacoco_partial_method_and_threshold_zero():
    assert rep("--path", FX, "--report", FX / "jacoco.xml", "--threshold", "0")["findings"] == []
    r = rep("--path", FX, "--report", FX / "jacoco.xml", "--threshold", "0.0")
    assert r["summary"]["threshold"] == 0.0


def test_threshold_from_profile(tmp_path):
    shutil.copy(FX / "lcov.info", tmp_path)
    (tmp_path / ".ey-agents").mkdir()
    (tmp_path / ".ey-agents/profile.yaml").write_text("testing: { coverage_threshold: 40 }\n")
    r = rep("--path", tmp_path, "--report", tmp_path / "lcov.info")
    assert r["summary"]["threshold"] == 40.0
    assert not [f for f in r["findings"] if f["rule"] == "EY-COV-001"]


def test_apex_resolves_to_repo_files():
    r = rep("--path", SAMPLES / "salesforce-dx", "--report", FX / "apex.json")
    files = [f["file"] for f in r["artifacts"]["files"]]
    assert files == ["force-app/main/default/classes/AccountService.cls",
                     "force-app/main/default/triggers/AccountTrigger.trigger"]


def test_jacoco_package_path_resolves_by_suffix():
    r = rep("--path", SAMPLES / "java-spring", "--report", FX / "jacoco.xml")
    assert r["artifacts"]["files"][0]["file"] == "src/main/java/com/example/orders/OrderService.java"


def test_windows_and_absolute_paths(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src/a.js").write_text("x\n")
    root = tmp_path.resolve().as_posix()
    (tmp_path / "lcov.info").write_text("SF:src\\lib\\b.js\nDA:1,0\nend_of_record\n"
                                        f"SF:{root}/src/a.js\nDA:1,1\nend_of_record\n")
    r = rep("--path", tmp_path, "--report", tmp_path / "lcov.info")
    assert {f["file"] for f in r["artifacts"]["files"]} == {"src/lib/b.js", "src/a.js"}


def test_merging_reports_and_include_exclude():
    r = rep("--path", FX, "--report", FX / "lcov.info", "--report", FX / "coverage-final.json")
    assert r["summary"]["formats"] == ["istanbul-final", "lcov"] and r["summary"]["files"] == 3
    r = rep("--path", FX, "--report", FX / "lcov.info", "--include", "src/utils/*")
    assert r["summary"]["files"] == 1
    r = rep("--path", FX, "--report", FX / "lcov.info", "--exclude", "src/utils/*")
    assert [f["file"] for f in r["artifacts"]["files"]] == ["src/components/Button.tsx"]


def test_ranges_and_parse_diff():
    assert S.ranges([8, 1, 2, 3, 5, 7]) == ["1-3", "5", "7-8"] and S.ranges([]) == []
    diff = ("diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -1 +1,2 @@\n-a\n+b\n+c\n"
            "@@ -9,0 +11 @@\n+d\n@@ -20,3 +22,0 @@\n-e\n"
            "diff --git a/gone.py b/gone.py\n--- a/gone.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n")
    assert S.parse_diff(diff) == {"x.py": {1, 2, 11}}


def _diff_repo(tmp_path):
    git_init(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/calc.py").write_text("".join(f"line{i}\n" for i in range(1, 11)))
    (tmp_path / "README.md").write_text("hi\n")
    git_commit(tmp_path, "base")
    lines = (tmp_path / "src/calc.py").read_text().splitlines()
    lines[3], lines[4], lines[8] = "changed4", "changed5", "changed9"
    (tmp_path / "src/calc.py").write_text("\n".join(lines) + "\n")
    (tmp_path / "src/new.py").write_text("new\n")
    git_commit(tmp_path, "change")
    da = "".join(f"DA:{i},{1 if i < 9 else 0}\n" for i in range(1, 11))
    (tmp_path / "cov.info").write_text("SF:src/calc.py\n" + da + "end_of_record\n")
    return tmp_path


def test_diff_coverage(tmp_path):
    repo = _diff_repo(tmp_path)
    r = rep("--path", repo, "--report", repo / "cov.info", "--diff-base", "HEAD~1")
    d = r["summary"]["diff"]
    assert (d["changed_coverable_lines"], d["covered"], d["pct"]) == (3, 2, 66.67)
    assert r["artifacts"]["diff"]["not_in_report"] == ["src/new.py"]
    assert r["artifacts"]["diff"]["files"][0]["uncovered_ranges"] == ["9"]
    got = rules(r)
    assert ("EY-COV-004", None) in got and ("EY-COV-005", "src/calc.py") in got
    assert call(S, "--path", repo, "--report", repo / "cov.info", "--diff-base", "HEAD~1",
                "--fail-on", "high").returncode == 1
    md = call(S, "--path", repo, "--report", repo / "cov.info", "--diff-base", "HEAD~1").stdout
    assert "Diff coverage since HEAD~1: 66.67%" in md


def test_diff_coverage_negative_and_no_changes(tmp_path):
    repo = _diff_repo(tmp_path)
    r = rep("--path", repo, "--report", repo / "cov.info", "--diff-base", "HEAD~1", "--threshold", "50")
    assert ("EY-COV-004", None) not in rules(r)  # 66.67% >= 50%
    r = rep("--path", repo, "--report", repo / "cov.info", "--diff-base", "HEAD")
    assert r["summary"]["diff"]["pct"] is None and not [f for f in r["findings"] if f["rule"].startswith("EY-COV-00")
                                                         and f["rule"] in ("EY-COV-004", "EY-COV-005")]
    assert "no changed coverable lines" in call(S, "--path", repo, "--report", repo / "cov.info",
                                                "--diff-base", "HEAD").stdout


def test_diff_needs_git(tmp_path, monkeypatch):
    shutil.copy(FX / "lcov.info", tmp_path)
    assert call(S, "--path", tmp_path, "--report", tmp_path / "lcov.info", "--diff-base", "main").returncode == 2
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert call(S, "--path", tmp_path, "--report", tmp_path / "lcov.info", "--diff-base", "main").returncode == 3


def test_exit_codes_markdown_and_sarif(tmp_path):
    assert call(S, "--path", FX, "--report", FX / "lcov.info", "--fail-on", "medium").returncode == 1
    assert call(S, "--path", FX, "--report", FX / "lcov.info", "--fail-on", "high").returncode == 0
    md = call(S, "--path", FX, "--report", FX / "lcov.info").stdout
    assert md.startswith("# Coverage gap report") and "| Severity | Rule | Location | Message |" in md
    out = tmp_path / "c.sarif"
    call(S, "--path", FX, "--report", FX / "lcov.info", "--format", "sarif", "--output", out)
    sarif = json.loads(out.read_text())
    assert sarif["version"] == "2.1.0" and sarif["runs"][0]["results"]


def test_help():
    r = run_cli("ey-coverage-gap-report", "coverage_gaps.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "exit codes:" in r.stdout


def test_golden_sample(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.chdir(FX)
    r = call(S, "--path", ".", "--format", "json", "--report", "cobertura.xml", "--report", "lcov.info")
    got = json.loads(r.stdout)
    golden = HERE / "golden/sample.json"
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(got, indent=2, ensure_ascii=False) + "\n")
    assert got == json.loads(golden.read_text())
