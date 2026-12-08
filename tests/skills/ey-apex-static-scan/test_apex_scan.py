"""ey-apex-static-scan: one positive and one negative snippet per built-in rule, the sample repo,
and Salesforce Code Analyzer normalisation through a fake `sf` executable."""
import json
import os
import re
import shutil
import sys

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import SAMPLES, call, load_script, run_cli

S = load_script("ey-apex-static-scan", "apex_scan.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
HERE = ROOT / "tests/skills/ey-apex-static-scan"
SAMPLE = SAMPLES / "salesforce-dx"
SVC = "force-app/main/default/classes/AccountService.cls"


def cls(body, head="public with sharing class A"):
    return f"{head} {{\n{body}\n}}\n"


APEX_POSITIVE = {
    "EY-APEX-001": cls("void m(List<Id> ids) {\n for (Id i : ids) {\n Account a = [SELECT Id FROM Account "
                       "WHERE Id = :i WITH USER_MODE];\n }\n}"),
    "EY-APEX-002": cls("void m() {\n Integer i = 0;\n while (i < 3) insert new Account(Name = 'x');\n"
                       " do { Database.update(accs); } while (false);\n}"),
    "EY-APEX-003": cls("Id owner = '0015g00000AbCdEAAA';"),
    "EY-APEX-004": "public class A {\n}\n",
    "EY-APEX-005": cls("List<Account> m(String n) {\n String q = 'SELECT Id FROM Account WHERE Name = \\'';\n"
                       " q += n + '\\'';\n return Database.query(q);\n}"),
    "EY-APEX-006": cls("List<Account> m() {\n return [SELECT Id FROM Account];\n}"),
    "EY-APEX-007": "@isTest\nprivate class T {\n @isTest static void t() { insert new Account(Name = 'x'); }\n}\n",
    "EY-APEX-008": ("@isTest(SeeAllData=true)\nprivate class T {\n"
                    " @isTest static void t() { System.assert(true); }\n}\n"),
}
APEX_NEGATIVE = {
    "EY-APEX-001": cls("void m() {\n for (Account a : [SELECT Id FROM Account WITH USER_MODE]) {\n ids.add(a.Id);\n"
                       " // [SELECT Id FROM Contact]\n }\n}"),
    "EY-APEX-002": cls("void m() {\n for (Account a : accs) {\n a.Name = 'insert x'; rows.add(a);\n }\n"
                       " update rows;\n}"),
    "EY-APEX-003": cls("String s = 'HelloWorldHello'; String t = '001'; // '0015g00000AbCdEAAA'"),
    "EY-APEX-004": "public inherited sharing class A {\n class Inner {}\n}\n",
    "EY-APEX-005": cls("List<Account> m(String n) {\n String q = 'SELECT Id FROM Account WHERE Name = \\'' + "
                       "String.escapeSingleQuotes(n) + '\\'';\n Database.queryWithBinds(q, b, AccessLevel.USER_MODE);\n"
                       " return Database.query(q, AccessLevel.USER_MODE);\n}"),
    "EY-APEX-006": cls("List<Account> m() {\n return (List<Account>) Security.stripInaccessible(AccessType.READABLE,"
                       " [SELECT Id FROM Account]).getRecords();\n}"),
    "EY-APEX-007": "@isTest\npublic class TestFactory {\n public static Account make() { return new Account(); }\n}\n",
    "EY-APEX-008": ("@isTest(SeeAllData=false)\nprivate class T {\n"
                    " @isTest static void t() { Assert.isTrue(true); }\n}\n"),
}
LWC_POSITIVE = {
    "EY-APEX-009": "renderedCallback() {\n  this.template.querySelector('div').innerHTML = this.html;\n}\n",
    "EY-APEX-010": "run(code) {\n  return eval(code) + new Function('a', code);\n}\n",
}
LWC_NEGATIVE = {
    "EY-APEX-009": "const x = el.innerHTML;\nif (el.innerHTML == x) {}\n// el.innerHTML = 'y';\n",
    "EY-APEX-010": "this.evaluate(x); retrieval(x); const s = 'eval(x)';\n",
}


def rules_in(fs):
    return {f["rule"] for f in fs}


@pytest.mark.parametrize("rule", sorted(APEX_POSITIVE))
def test_apex_rule_positive(rule):
    assert rule in rules_in(S.scan_apex(APEX_POSITIVE[rule], "classes/A.cls"))


@pytest.mark.parametrize("rule", sorted(APEX_NEGATIVE))
def test_apex_rule_negative(rule):
    assert rule not in rules_in(S.scan_apex(APEX_NEGATIVE[rule], "classes/A.cls"))


@pytest.mark.parametrize("rule", sorted(LWC_POSITIVE))
def test_lwc_rule_positive(rule):
    assert rule in rules_in(S.scan_lwc(LWC_POSITIVE[rule], "lwc/a/a.js"))


@pytest.mark.parametrize("rule", sorted(LWC_NEGATIVE))
def test_lwc_rule_negative(rule):
    assert rule not in rules_in(S.scan_lwc(LWC_NEGATIVE[rule], "lwc/a/a.js"))


def test_rule_details():
    dml = [f for f in S.scan_apex(APEX_POSITIVE["EY-APEX-002"], "classes/A.cls") if f["rule"] == "EY-APEX-002"]
    assert [f["line"] for f in dml] == [4, 5]
    direct = cls("List<Account> m(String n) {\n return Database.query('SELECT Id FROM Account WHERE Name = ' + n);\n}")
    assert "EY-APEX-005" in rules_in(S.scan_apex(direct, "classes/A.cls"))
    assert "EY-APEX-006" not in rules_in(S.scan_apex(APEX_POSITIVE["EY-APEX-006"], "triggers/T.trigger"))
    assert "EY-APEX-004" not in rules_in(S.scan_apex("public interface I {}\n", "classes/I.cls"))
    trig = "trigger T on Account (before insert, after update) {\n for (Account a : Trigger.new) { a.Name = 'x'; }\n}"
    assert S.scan_apex(trig, "triggers/T.trigger") == []
    assert S.is_lwc_js("force-app/lwc/a/a.js") and not S.is_lwc_js("force-app/lwc/a/__tests__/a.test.js")
    assert not S.is_lwc_js("force-app/aura/a/aController.js")


def test_rules_reference_matches_script():
    ref = (ROOT / "toolkits/salesforce/ey-apex-static-scan/references/apex-rules.md").read_text()
    table = {m[0]: m[1:] for m in re.findall(r"^\| (EY-APEX-\d{3}) \| ([^|]+?) \| (\w+) \| (\w+) \|", ref, re.M)}
    assert table == {rid: (title, sev, conf) for rid, title, sev, conf in S.RULES}


def test_sample_repo_builtin():
    rep = json.loads(call(S, "--path", SAMPLE, "--engine", "builtin", "--format", "json").stdout)
    jsonschema.validate(rep, SCHEMA)
    got = {(f["rule"], f["file"], f["line"]) for f in rep["findings"]}
    assert got == {("EY-APEX-001", SVC, 5), ("EY-APEX-002", SVC, 7), ("EY-APEX-004", SVC, 1),
                   ("EY-APEX-005", SVC, 12), ("EY-APEX-006", SVC, 5), ("EY-APEX-006", SVC, 12),
                   ("EY-APEX-009", "force-app/main/default/lwc/accountList/accountList.js", 8)}
    assert rep["summary"]["files_scanned"] == {"apex": 3, "lwc": 1} and rep["summary"]["engine"] == "builtin"


def test_clean_fixture_and_exit_codes(tmp_path):
    clean = HERE / "fixtures/clean"
    r = call(S, "--path", clean, "--engine", "builtin", "--format", "json", "--fail-on", "low")
    assert r.returncode == 0 and json.loads(r.stdout)["findings"] == []
    assert call(S, "--path", SAMPLE, "--engine", "builtin", "--fail-on", "high").returncode == 1
    assert call(S, "--path", SAMPLE, "--engine", "builtin", "--fail-on", "critical").returncode == 0
    assert call(S, "--path", tmp_path / "missing").returncode == 2
    jest = tmp_path / "lwc/a/__tests__"
    jest.mkdir(parents=True)
    (jest / "a.test.js").write_text(LWC_POSITIVE["EY-APEX-009"])
    assert json.loads(call(S, "--path", tmp_path, "--engine", "builtin", "--format", "json").stdout)["findings"] == []


def test_markdown_and_sarif(tmp_path):
    md = call(S, "--path", SAMPLE, "--engine", "builtin").stdout
    assert md.startswith("# Apex & LWC static scan") and "| high | EY-APEX-001 |" in md
    out = tmp_path / "apex.sarif"
    assert call(S, "--path", SAMPLE, "--engine", "builtin", "--format", "sarif", "--output", out).returncode == 0
    sarif = json.loads(out.read_text())
    assert sarif["version"] == "2.1.0"
    assert {r["id"] for r in sarif["runs"][0]["tool"]["driver"]["rules"]} >= {r[0] for r in S.RULES}
    assert sarif["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == SVC


def test_help():
    r = run_cli("ey-apex-static-scan", "apex_scan.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "exit codes:" in r.stdout


# ---- Salesforce Code Analyzer through a fake sf -------------------------------------------------
FAKE_SF = r'''
import os, shutil, sys
d = os.environ["FAKE_SF_DIR"]
a = sys.argv[1:]
with open(os.path.join(d, "calls.log"), "a") as fh:
    fh.write(" ".join(a) + "\n")
if a[:2] == ["code-analyzer", "--help"]:
    sys.exit(0 if os.path.exists(os.path.join(d, "analyzer.on")) else 1)
if a[:2] == ["code-analyzer", "run"]:
    src = os.path.join(d, "analyzer.json")
    if os.path.exists(src):
        shutil.copy(src, a[a.index("--output-file") + 1])
    sys.exit(0)
sys.exit(2)
'''


def fake_sf(tmp_path, monkeypatch, analyzer=None, on=True):
    d = tmp_path / "fakesf"
    d.mkdir()
    (d / "fake_sf.py").write_text(FAKE_SF)
    sh = d / "sf"
    sh.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{d / "fake_sf.py"}" "$@"\n')
    sh.chmod(0o755)
    (d / "sf.cmd").write_text(f'@"{sys.executable}" "{d / "fake_sf.py"}" %*\n')
    if on:
        (d / "analyzer.on").write_text("")
    if analyzer is not None:
        (d / "analyzer.json").write_text(analyzer if isinstance(analyzer, str) else json.dumps(analyzer))
    monkeypatch.setenv("FAKE_SF_DIR", str(d))
    monkeypatch.setenv("PATH", str(d))
    return d


def sample_copy(tmp_path):
    repo = tmp_path / "repo"
    shutil.copytree(SAMPLE, repo)
    (repo / "node_modules").mkdir()
    (repo / "node_modules/x.js").write_text("eval(x)")
    return repo


def analyzer_json(repo):
    return {"runDir": str(repo) + os.sep, "violationCounts": {"total": 4}, "violations": [
        {"rule": "ApexSOQLInjection", "engine": "pmd", "severity": 2, "primaryLocationIndex": 0,
         "locations": [{"file": str(repo / SVC), "startLine": 12, "endLine": 12}], "message": "Avoid SOQL injection",
         "resources": ["https://pmd.github.io/latest/pmd_rules_apex_security.html"]},
        {"rule": "ApexDoc", "engine": "pmd", "severity": 5,
         "locations": [{"file": "force-app\\main\\default\\classes\\AccountService.cls", "startLine": 1}],
         "message": "Missing ApexDoc comment"},
        {"rule": "no-eval", "engine": "eslint", "severity": 3,
         "locations": [{"file": str(repo / "node_modules/x.js"), "startLine": 1}], "message": "eval"},
        {"rule": "Odd", "engine": "regex", "severity": 9, "locations": [], "message": ""},
    ]}


def test_code_analyzer_normalised(tmp_path, monkeypatch):
    repo = sample_copy(tmp_path)
    d = fake_sf(tmp_path, monkeypatch, analyzer_json(repo))
    rep = json.loads(call(S, "--path", repo, "--format", "json").stdout)
    jsonschema.validate(rep, SCHEMA)
    assert rep["summary"]["engine"] == "code-analyzer"
    got = [(f["rule"], f["severity"], f["file"], f["line"]) for f in rep["findings"]]
    assert got == [("pmd:ApexSOQLInjection", "high", SVC, 12), ("regex:Odd", "medium", None, None),
                   ("pmd:ApexDoc", "info", SVC, 1)]
    assert rep["findings"][0]["recommendation"].startswith("See https://pmd.github.io")
    assert "code-analyzer run --workspace" in (d / "calls.log").read_text()
    inc = json.loads(call(S, "--path", repo, "--format", "json", "--include", "force-app/**/lwc/**").stdout)
    assert [f["file"] for f in inc["findings"]] == [None]


def test_code_analyzer_unavailable_falls_back_or_exits_3(tmp_path, monkeypatch):
    fake_sf(tmp_path, monkeypatch, on=False)
    r = call(S, "--path", SAMPLE, "--format", "json")
    assert json.loads(r.stdout)["summary"]["engine"] == "builtin"
    assert call(S, "--path", SAMPLE, "--engine", "code-analyzer").returncode == 3
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert json.loads(call(S, "--path", SAMPLE, "--format", "json").stdout)["summary"]["engine"] == "builtin"
    r = call(S, "--path", SAMPLE, "--engine", "code-analyzer")
    assert r.returncode == 3 and "code-analyzer" in r.stderr


def test_code_analyzer_bad_output(tmp_path, monkeypatch):
    d = fake_sf(tmp_path, monkeypatch)
    assert call(S, "--path", SAMPLE).returncode == 2  # no output file written
    (d / "analyzer.json").write_text("{not json")
    r = call(S, "--path", SAMPLE)
    assert r.returncode == 2 and "not JSON" in r.stderr


def test_to_rel_windows_and_outside(tmp_path):
    root = tmp_path.resolve()
    assert S.to_rel("a\\b\\C.cls", root, None) == "a/b/C.cls"
    assert S.to_rel(str(root / "x" / "y.cls"), root, None) == "x/y.cls"
    assert S.to_rel("/elsewhere/z.cls", root, None) == "/elsewhere/z.cls"


def test_golden_sample(monkeypatch, deterministic):
    golden = HERE / "golden/sample.json"
    monkeypatch.chdir(SAMPLE)
    rep = json.loads(call(S, "--path", ".", "--engine", "builtin", "--format", "json").stdout)
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
