"""ey-flaky-test-detector: JUnit fixtures from five runs, Surefire reruns, bad files and --rerun (fake command)."""
import json
import sys

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import call, load_script, run_cli

S = load_script("ey-flaky-test-detector", "flaky_tests.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
HERE = ROOT / "tests/skills/ey-flaky-test-detector"
FX = HERE / "fixtures"


def rep(*args):
    r = call(S, "--format", "json", "--quiet", *args)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    jsonschema.validate(out, SCHEMA)
    return out


def by_rule(out):
    return {(f["rule"], f["test"]) for f in out["findings"]}


def test_flaky_positive_and_stats():
    out = rep("--results", FX / "runs")
    f = next(x for x in out["findings"] if x["rule"] == "EY-FLK-001")
    assert f["test"] == "com.ex.CartTest::checkout" and f["severity"] == "high" and f["confidence"] == "medium"
    row = next(r for r in out["artifacts"]["tests"] if r["test"] == "com.ex.CartTest::checkout")
    assert (row["runs"], row["failures"], row["failure_rate"]) == (5, 2, 0.4)
    assert row["duration_mean"] == 1.3 and row["duration_cv"] == 0.109
    assert row["top_failure"] == {"message": "Timeout after 5003ms waiting for payment", "count": 2}  # digits grouped
    assert out["artifacts"]["tests"][0]["test"] == "com.ex.CartTest::checkout"  # flaky rows first


def test_stable_skipped_and_failing_are_not_flaky():
    out = rep("--results", FX / "runs")
    flaky = {t for r, t in by_rule(out) if r == "EY-FLK-001"}
    assert flaky == {"com.ex.CartTest::checkout"}  # addsItem always passes, ignored is skipped
    assert ("EY-FLK-003", "com.ex.CartTest::broken") in by_rule(out)
    ignored = [r for r in out["artifacts"]["tests"] if r["test"].endswith("ignored")]
    assert ignored == []


def test_duration_rule_positive_and_negative():
    out = rep("--results", FX / "runs")
    assert {t for r, t in by_rule(out) if r == "EY-FLK-002"} == {"com.ex.CartTest::slow"}  # checkout CV 0.1


def test_min_runs():
    out = rep("--results", FX / "runs")
    assert out["artifacts"]["inconsistent_below_min_runs"] == ["com.ex.MiscTest::rare"]
    out = rep("--results", FX / "runs", "--min-runs", "2")
    assert ("EY-FLK-001", "com.ex.MiscTest::rare") in by_rule(out)
    out = rep("--results", FX / "runs", "--min-runs", "6")
    assert out["findings"] == [] and out["summary"]["inconsistent_below_min_runs"] == 2


def test_severity_bands():
    ok, bad = '<testcase classname="c" name="t" time="1"/>', '<testcase classname="c" name="t"><failure/></testcase>'
    xml = "<testsuites>" + "".join(f'<testsuite name="s">{ok}{bad if i == 0 else ""}</testsuite>'
                                   for i in range(10)) + "</testsuites>"
    rows = S.parse_junit(xml)
    findings, *_ = S.analyse(rows, 3)
    assert findings[0]["severity"] == "low" and findings[0]["confidence"] == "high"  # 1 of 11, >= 10 runs
    assert "(no message)" in findings[0]["message"]


def test_surefire_flaky_reruns_and_glob():
    out = rep("--results", str(FX / "surefire-*.xml"))
    assert by_rule(out) == {("EY-FLK-001", "com.ex.PayTest::charges")}
    assert out["summary"]["executions"] == 4


def test_glob_with_double_star_and_single_file():
    assert rep("--results", str(FX / "**" / "run*.xml"))["summary"]["files_parsed"] == 5
    assert rep("--results", FX / "runs/run1.xml")["summary"]["files_parsed"] == 1


def test_bad_files_are_skipped_not_fatal():
    out = rep("--results", FX / "runs", "--results", FX / "bad")
    assert out["summary"]["files_skipped"] == 2 and out["summary"]["files_parsed"] == 5
    assert "skipped unreadable files: 2" in call(S, "--results", FX / "runs", "--results", FX / "bad").stdout


def test_parse_details():
    rows = S.parse_junit('<testsuite name="Suite"><testcase name="a" time="x" file="t.py"/>'
                         '<testcase name="b"><error type="Boom"/></testcase></testsuite>')
    assert rows[0] == {"id": "Suite::a", "file": "t.py", "time": None, "outcome": "pass", "message": None}
    assert rows[1]["message"] == "Boom"
    assert S.parse_junit('<testsuite><testcase name="solo"/></testsuite>')[0]["id"] == "solo"


def test_usage_errors(tmp_path):
    assert call(S).returncode == 2  # neither --results nor --rerun
    assert call(S, "--results", tmp_path).returncode == 2  # no XML found
    assert call(S, "--results", FX / "runs", "--min-runs", "1").returncode == 2
    assert call(S, "--rerun", "pytest", "--times", "0").returncode == 2
    assert call(S, "--rerun", "pytest", "--timeout", "0").returncode == 2
    assert call(S, "--rerun", "  ").returncode == 2
    assert call(S, "--results", FX / "runs", "--path", tmp_path / "nope").returncode == 2


def test_exit_codes_and_markdown():
    assert call(S, "--results", FX / "runs", "--fail-on", "high").returncode == 1
    assert call(S, "--results", FX / "runs", "--fail-on", "critical").returncode == 0
    md = call(S, "--results", FX / "runs").stdout
    assert md.startswith("# Flaky test report") and "| Severity | Rule | Test | Message |" in md


FAKE = """import os, sys, time
from pathlib import Path
i = int(os.environ["EY_RUN_INDEX"])
if len(sys.argv) > 2 and i == 1:
    time.sleep(5)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
fail = '<failure message="race"/>' if i % 2 else ''
(out / "junit.xml").write_text(f'<testsuite name="s"><testcase classname="c" name="t" time="1">{fail}</testcase>'
                               '<testcase classname="c" name="ok" time="1"/></testsuite>')
sys.exit(1 if fail else 0)
"""


def test_rerun_runs_command_with_output_dir(tmp_path):
    script = tmp_path / "fake.py"
    script.write_text(FAKE)
    cmd = f'"{sys.executable}" "{script}" {{output_dir}}'
    out = rep("--path", tmp_path, "--rerun", cmd, "--times", "4")
    assert out["summary"]["reruns"]["exit_codes"] == [0, 1, 0, 1]
    assert by_rule(out) == {("EY-FLK-001", "c::t")} and out["summary"]["files_parsed"] == 4


def test_rerun_timeout_and_copy_results(tmp_path):
    script = tmp_path / "fake.py"
    script.write_text(FAKE)
    reports = tmp_path / "reports"
    cmd = f'"{sys.executable}" "{script}" "{reports}" slow'
    out = rep("--path", tmp_path, "--rerun", cmd, "--times", "3", "--timeout", "2",
              "--results", str(reports / "*.xml"))
    r = out["summary"]["reruns"]
    assert r["timeouts"] == 1 and r["exit_codes"][1] is None and out["summary"]["files_parsed"] == 3


@pytest.mark.skipif(sys.platform == "win32", reason="Windows cannot execute shebang scripts directly")
def test_rerun_relative_executable_and_no_output(tmp_path):
    (tmp_path / "bin").mkdir()
    script = tmp_path / "bin/noop.py"
    script.write_text("#!/usr/bin/env python3\n")
    script.chmod(0o755)
    r = call(S, "--path", tmp_path, "--rerun", "bin/noop.py", "--times", "1")
    assert r.returncode == 2 and "{output_dir}" in r.stderr


def test_rerun_unexecutable_command_is_usage_error(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise OSError(193, "%1 is not a valid Win32 application")

    monkeypatch.setattr(S.subprocess, "run", boom)
    r = call(S, "--path", tmp_path, "--rerun", f"{sys.executable} -c pass", "--times", "1")
    assert r.returncode == 2 and "cannot execute" in r.stderr


def test_rerun_missing_command(tmp_path):
    assert call(S, "--path", tmp_path, "--rerun", "no-such-test-runner-xyz", "--times", "1").returncode == 3


def test_split_command_windows_and_posix():
    assert S.split_command('pytest -k "a b"', windows=False) == ["pytest", "-k", "a b"]
    assert S.split_command('"C:\\Py\\python.exe" -m pytest --junitxml={output_dir}\\j.xml', windows=True) == [
        "C:\\Py\\python.exe", "-m", "pytest", "--junitxml={output_dir}\\j.xml"]


def test_help():
    r = run_cli("ey-flaky-test-detector", "flaky_tests.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "EXECUTES" in r.stdout and "exit codes:" in r.stdout


def test_golden_sample(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.chdir(FX)
    got = json.loads(call(S, "--path", ".", "--format", "json", "--results", "runs",
                          "--results", "surefire-rerun.xml").stdout)
    golden = HERE / "golden/sample.json"
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(got, indent=2, ensure_ascii=False) + "\n")
    assert got == json.loads(golden.read_text())
