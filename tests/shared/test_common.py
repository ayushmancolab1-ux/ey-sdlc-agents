import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import _ey_common as c
import jsonschema
import pytest

from tests.conftest import ROOT

SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())


def args(**kw):
    base = dict(format="md", output=None, save=False, fail_on="none", profile=None, quiet=True, path=".")
    base.update(kw)
    return SimpleNamespace(**base)


def test_parser_has_common_flags(capsys):
    ap = c.build_parser("ey-x", "1.0.0", "desc", "example: python3 x.py --path .")
    a = ap.parse_args(["--path", "p", "--format", "json", "--fail-on", "high", "--include", "*.py", "--quiet"])
    assert (a.path, a.format, a.fail_on, a.include, a.quiet) == ("p", "json", "high", ["*.py"], True)
    with pytest.raises(SystemExit):
        ap.parse_args(["--version"])
    assert "ey-x 1.0.0" in capsys.readouterr().out


def test_exit_codes_and_run_main():
    fs = [c.finding("1", "R", "medium", "m")]
    assert c.exit_code(fs, "none") == 0
    assert c.exit_code(fs, "medium") == 1
    assert c.exit_code(fs, "high") == 0

    def boom_usage():
        raise c.UsageError("bad")

    def boom_dep():
        raise c.MissingDependency("sf")

    assert c.run_main(boom_usage) == 2 and c.run_main(boom_dep) == 3 and c.run_main(lambda: 0) == 0


def test_finding_rejects_bad_severity():
    with pytest.raises(ValueError):
        c.finding("1", "R", "severe", "m")


def test_report_md_sarif_and_schema(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    fs = [
        c.finding(
            f"F{i}",
            "R1",
            "low" if i % 2 else "high",
            f"msg|{i}",
            "a/b.py",
            i + 1,
            recommendation="fix",
            fingerprint="abc",
        )
        for i in range(55)
    ]
    fs.append(c.finding("G", "R2", "info", "no file"))
    rep = c.make_report("ey-x", "1.0.0", ".", {"n": 56}, fs)
    jsonschema.validate(rep, SCHEMA)
    assert rep["generated_at"] == "2023-11-14T22:13:20Z"
    assert rep["findings"][0]["severity"] == "high"
    md = c.render_md(rep, "T", ["one", "two"])
    assert md.startswith("# T") and "Showing 50 of 56" in md and "msg\\|0" in md
    assert c.render_md(c.make_report("ey-x", "1.0.0", ".", {}, []), "T", []).strip().endswith("No findings.")
    sarif = c.to_sarif(rep, {"R1": "rule one"}, info_uri="https://example.invalid")
    run = sarif["runs"][0]
    assert sarif["version"] == "2.1.0" and len(run["results"]) == 56
    assert {r["id"] for r in run["tool"]["driver"]["rules"]} == {"R1", "R2"}
    assert "locations" not in run["results"][-1]

    out = tmp_path / "o" / "r.sarif"
    assert c.emit(args(format="sarif", output=str(out), fail_on="high"), rep, md) == 1
    assert json.loads(out.read_text())["version"] == "2.1.0"
    assert c.emit(args(format="json", save=True), rep, md, root=tmp_path, profile={"paths": {"reports": "rep"}}) == 0
    saved = list((tmp_path / "rep" / "ey-x").glob("*.json"))
    assert saved and saved[0].name == "20231114-2213.json"
    assert json.loads(capsys.readouterr().out)["tool"] == "ey-x"


def test_iter_files_without_git(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "_git_files", lambda root: None)
    for rel in ["src/a.py", "src/b.min.js", "node_modules/x/y.js", "build/o.py", "docs/n.md", "secret.log"]:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x")
    (tmp_path / ".gitignore").write_text("# c\n*.log\n/docs/\n!keep\n")
    assert c.iter_files(tmp_path) == [".gitignore", "src/a.py"]
    assert c.iter_files(tmp_path, suffixes=(".py",)) == ["src/a.py"]
    assert c.iter_files(tmp_path, include=["src/**"], exclude=["**/a.py"]) == []
    assert c.iter_files(tmp_path, include=["src"]) == ["src/a.py"]


def test_iter_files_with_git(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_text("ignored.txt\n")
    (tmp_path / "ignored.txt").write_text("x")
    (tmp_path / "kept.txt").write_text("x")
    assert c.iter_files(tmp_path) == [".gitignore", "kept.txt"]
    assert c.has_git_repo(tmp_path)


def test_profile_loading(tmp_path):
    assert c.load_profile(args(), tmp_path) == {}
    (tmp_path / ".ey-agents").mkdir()
    (tmp_path / ".ey-agents/profile.yaml").write_text("paths: { reports: r }\ntesting: { coverage_threshold: 70 }\n")
    prof = c.load_profile(args(), tmp_path)
    assert c.profile_get(prof, "testing.coverage_threshold") == 70
    assert c.profile_get(prof, "x.y", "d") == "d"
    with pytest.raises(c.UsageError):
        c.load_profile(args(profile=str(tmp_path / "nope.yaml")), tmp_path)
    bad = tmp_path / "bad.yaml"
    bad.write_text("a: [1\n")
    with pytest.raises(c.UsageError):
        c.load_profile(args(profile=str(bad)), tmp_path)


def test_run_git_and_missing_tool(tmp_path):
    with pytest.raises(c.MissingDependency):
        c.run(["definitely-not-a-tool-xyz"])
    with pytest.raises(c.UsageError):
        c.git(["log"], tmp_path)  # not a repo
    assert c.run(["git", "--version"]).returncode == 0


def test_target_root_and_redaction(tmp_path):
    assert c.target_root(args(path=str(tmp_path))) == tmp_path.resolve()
    with pytest.raises(c.UsageError):
        c.target_root(args(path=str(tmp_path / "missing")))
    assert c.redact("abcdefgh") == "abcd…[redacted 4 chars]"
    assert len(c.fingerprint("x")) == 64


def test_safe_xml():
    assert (
        c.safe_xml_fromstring('<?xml version="1.0"?><!DOCTYPE report PUBLIC "-//X//EN" "r.dtd"><r a="1"/>').tag == "r"
    )
    for bad in ('<!DOCTYPE r [<!ENTITY a "x">]><r>&a;</r>', '<!ENTITY a SYSTEM "file:///etc/passwd">'):
        with pytest.raises(ValueError):
            c.safe_xml_fromstring(bad)


def test_load_yaml_prefers_pyyaml():
    assert c.load_yaml("a: [1, 2]\n") == {"a": [1, 2]}


def test_log_prints_unless_quiet(capsys):
    c.log(args(quiet=False), "hello")
    c.log(args(quiet=True), "silent")
    assert capsys.readouterr().err == "hello\n"


def test_posix_rel(tmp_path):
    (tmp_path / "a").mkdir()
    assert c.posix_rel(tmp_path / "a" / "b.txt", tmp_path) == "a/b.txt"


def test_read_text(tmp_path):
    p = Path(tmp_path / "x.txt")
    p.write_bytes(b"ok\xff")
    assert c.read_text(p).startswith("ok")


def test_reports_dir_stays_inside_repo(tmp_path):
    assert c.reports_dir(tmp_path, {}) == (tmp_path / ".ey-agents/reports").resolve()
    assert c.reports_dir(tmp_path, {"paths": {"reports": "out/r"}}) == (tmp_path / "out/r").resolve()
    for bad in ("../elsewhere", "/tmp/x", "a/../../b"):
        with pytest.raises(c.UsageError):
            c.reports_dir(tmp_path, {"paths": {"reports": bad}})


@pytest.mark.skipif(sys.platform == "win32", reason="symlinks need admin rights on Windows runners")
def test_inside_repo_rejects_symlink_escape(tmp_path):
    repo, outside = tmp_path / "repo", tmp_path / "outside"
    repo.mkdir()
    outside.mkdir()
    (repo / "docs").symlink_to(outside, target_is_directory=True)
    (repo / "out.json").symlink_to(outside / "x.json")
    assert c.inside_repo(repo, "a/b.md") == (repo / "a/b.md").resolve()
    for bad in ("docs/REPO_MAP.md", "out.json"):
        with pytest.raises(c.UsageError):
            c.inside_repo(repo, bad)
