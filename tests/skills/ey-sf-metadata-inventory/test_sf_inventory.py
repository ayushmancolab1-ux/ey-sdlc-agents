"""ey-sf-metadata-inventory: component mapping, relationships, one positive and one negative case per
finding rule, package.xml generation and --changed-since against a git copy of the fixture."""
import json
import re
import shutil

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import SAMPLES, call, git_commit, git_init, load_script, run_cli

S = load_script("ey-sf-metadata-inventory", "sf_inventory.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
HERE = ROOT / "tests/skills/ey-sf-metadata-inventory"
PROJECT = HERE / "fixtures/project"
SAMPLE = SAMPLES / "salesforce-dx"
D = "force-app/main/default"


def inv(path, *extra):
    r = call(S, "--path", path, "--format", "json", *extra)
    assert r.returncode == 0, r.stderr
    rep = json.loads(r.stdout)
    jsonschema.validate(rep, SCHEMA)
    return rep


def rules(rep):
    return {(f["rule"], f["file"]) for f in rep["findings"]}


@pytest.mark.parametrize("rel,expected", [
    (f"{D}/classes/A.cls", ("ApexClass", "A")),
    (f"{D}/classes/A.cls-meta.xml", ("ApexClass", "A")),
    (f"{D}/lwc/myCmp/__tests__/myCmp.test.js", ("LightningComponentBundle", "myCmp")),
    (f"{D}/aura/old/oldController.js", ("AuraDefinitionBundle", "old")),
    (f"{D}/staticresources/lib/js/x.js", ("StaticResource", "lib")),
    (f"{D}/staticresources/logo.png", ("StaticResource", "logo")),
    (f"{D}/objects/Invoice__c/fields/Amount__c.field-meta.xml", ("CustomField", "Invoice__c.Amount__c")),
    (f"{D}/objects/Account/recordTypes/Partner.recordType-meta.xml", ("RecordType", "Account.Partner")),
    (f"{D}/layouts/Account-Account Layout.layout-meta.xml", ("Layout", "Account-Account Layout")),
    (f"{D}/email/Notices/Welcome.email", ("EmailTemplate", "Notices/Welcome")),
    (f"{D}/misc/Odd.weirdType-meta.xml", ("?weirdType", "Odd")),
    (f"{D}/lwc/jsconfig.json", None),
    (f"{D}/flows/README.md", None),
    (f"{D}/flows/noext", None),
])
def test_classify(rel, expected):
    assert S.classify(rel) == expected


def test_sample_repo_inventory():
    rep = inv(SAMPLE)
    s, a = rep["summary"], rep["artifacts"]
    assert s["by_type"] == {"ApexClass": 2, "ApexTrigger": 1, "CustomField": 1, "LightningComponentBundle": 1}
    assert a["apex_tests"] == {"AccountService": ["AccountServiceTest"]}
    assert a["triggers"] == {"AccountTrigger": {"object": "Account", "handlers": ["AccountService"],
                                                "events": ["after insert"]}}
    assert a["lwc"] == {"accountList": {"depends_on": ["nameUtils"], "missing": ["nameUtils"]}}
    assert a["objects"] == {"Account": {"custom": False, "fields": ["Tier__c"]}}
    assert rules(rep) == {("EY-SFINV-001", f"{D}/classes/AccountServiceTest.cls-meta.xml"),
                          ("EY-SFINV-004", f"{D}/lwc/accountList/accountList.js")}


def test_fixture_project_relationships_and_rules():
    rep = inv(PROJECT)
    s, a = rep["summary"], rep["artifacts"]
    assert s["package_directories"] == ["force-app", "extra"]  # "extra\\" normalised from a Windows-style path
    assert "ExtraTool" in a["components"]["ApexClass"] and "README.md" not in json.dumps(a["components"])
    assert a["components"]["Layout"] == ["Invoice__c-Invoice Layout"]
    assert a["components"]["EmailTemplate"] == ["Notices/Welcome"]
    assert a["apex_tests"]["OrderService"] == ["OrderServiceTest"]          # by naming convention
    assert a["apex_tests"]["OrderHandler"] == ["HandlerSuite"]              # by reference
    assert a["apex_tests"]["Util"] == [] and "Shape" not in a["apex_tests"]  # comment-only mention; interface
    assert a["triggers"]["OrderTrigger"]["handlers"] == ["OrderHandler"]
    assert a["triggers"]["OrderTrigger"]["events"] == ["before insert", "after update"]
    assert a["lwc"]["orderList"] == {"depends_on": ["childCard", "lazyThing", "missingBadge"],
                                     "missing": ["lazyThing", "missingBadge"]}
    assert a["objects"]["Invoice__c"] == {"custom": True, "fields": ["Amount__c"]}
    assert a["unrecognised"] == [f"{D}/misc/Odd.weirdType-meta.xml"]
    found = rules(rep)
    positive = {("EY-SFINV-001", f"{D}/triggers/InlineTrigger.trigger-meta.xml"),
                ("EY-SFINV-002", f"{D}/flows/Invoice_Approval.flow-meta.xml"),
                ("EY-SFINV-003", f"{D}/classes/Util.cls"),
                ("EY-SFINV-004", f"{D}/lwc/orderList/orderList.js"),
                ("EY-SFINV-005", f"{D}/triggers/InlineTrigger.trigger"),
                ("EY-SFINV-006", f"{D}/classes/Broken.cls-meta.xml")}
    negative = {("EY-SFINV-001", f"{D}/triggers/OrderTrigger.trigger-meta.xml"),
                ("EY-SFINV-002", f"{D}/classes/OrderService.cls-meta.xml"),
                ("EY-SFINV-003", f"{D}/classes/OrderHandler.cls"),
                ("EY-SFINV-004", f"{D}/lwc/childCard/childCard.js"),
                ("EY-SFINV-005", f"{D}/triggers/OrderTrigger.trigger"),
                ("EY-SFINV-006", f"{D}/classes/OrderService.cls-meta.xml")}
    assert positive <= found and not negative & found
    assert {r[0] for r in S.RULES} == {f["rule"] for f in rep["findings"]}


def test_rules_reference_matches_script():
    ref = (ROOT / "toolkits/salesforce/ey-sf-metadata-inventory/references/metadata-types.md").read_text()
    table = {m[0]: m[1:] for m in re.findall(r"^\| (EY-SFINV-\d{3}) \| ([^|]+?) \| (\w+) \|", ref, re.M)}
    assert table == {rid: (title, sev) for rid, title, sev in S.RULES}


def test_manifest_all_components_and_api_version(tmp_path):
    out = tmp_path / "out" / "package.xml"
    rep = inv(PROJECT, "--generate-manifest", out, "--api-version", "63.0")
    xml = out.read_text()
    root = S.ey.safe_xml_fromstring(xml)
    ns = "{http://soap.sforce.com/2006/04/metadata}"
    names = [t.findtext(f"{ns}name") for t in root.findall(f"{ns}types")]
    assert names == sorted(names) and root.findtext(f"{ns}version") == "63.0"
    apex = next(t for t in root.findall(f"{ns}types") if t.findtext(f"{ns}name") == "ApexClass")
    members = [m.text for m in apex.findall(f"{ns}members")]
    assert members == sorted(members) and "OrderService" in members
    assert rep["artifacts"]["manifest"]["members"] == rep["summary"]["components"]
    assert ("EY-SFINV-002", f"{D}/flows/Invoice_Approval.flow-meta.xml") not in rules(rep)  # 63.0 == reference
    assert "&amp;" in S.manifest_xml([("X", "a&b")], "62.0")


def _git_project(tmp_path):
    repo = tmp_path / "repo"
    shutil.copytree(PROJECT, repo)
    git_init(repo)
    git_commit(repo, "base")
    cls = repo / D / "classes"
    (cls / "OrderService.cls").write_text("public with sharing class OrderService {\n  // changed\n}\n")
    (cls / "NewThing.cls").write_text("public with sharing class NewThing {\n}\n")
    (repo / D / "lwc/childCard/childCard.html").write_text("<template></template>\n")
    (repo / D / "triggers/InlineTrigger.trigger").unlink()
    return repo


def test_changed_since_manifest(tmp_path):
    repo = _git_project(tmp_path)
    out = tmp_path / "changed.xml"
    rep = inv(repo, "--changed-since", "main", "--generate-manifest", out)
    ch = rep["artifacts"]["changed"]
    assert ch["components"] == ["ApexClass:NewThing", "ApexClass:OrderService", "LightningComponentBundle:childCard"]
    assert ch["deleted"] == [f"{D}/triggers/InlineTrigger.trigger"]
    assert rep["summary"]["changed_components"] == 3
    xml = out.read_text()
    assert "<members>childCard</members>" in xml and "OrderHandler" not in xml
    md = call(S, "--path", repo, "--changed-since", "main").stdout
    assert "Changed since main: 3 components" in md


def test_usage_errors(tmp_path, monkeypatch):
    assert call(S, "--path", tmp_path).returncode == 2  # no sfdx-project.json
    (tmp_path / "sfdx-project.json").write_text("{bad")
    assert call(S, "--path", tmp_path).returncode == 2
    (tmp_path / "sfdx-project.json").write_text('{"packageDirectories": []}')
    r = call(S, "--path", tmp_path)
    assert r.returncode == 2 and "packageDirectories" in r.stderr
    (tmp_path / "sfdx-project.json").write_text('[1, 2]')
    assert call(S, "--path", tmp_path).returncode == 2
    assert call(S, "--path", PROJECT, "--api-version", "v62").returncode == 2
    repo = _git_project(tmp_path)
    assert call(S, "--path", repo, "--changed-since", "no-such-ref").returncode == 2
    plain = tmp_path / "plain"
    shutil.copytree(PROJECT, plain)
    assert call(S, "--path", plain, "--changed-since", "main").returncode == 2  # not a git repository
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    r = call(S, "--path", plain, "--changed-since", "main")
    assert r.returncode == 3 and "git" in r.stderr


def test_markdown_fail_on_and_help(tmp_path):
    out = tmp_path / "p.xml"
    r = call(S, "--path", PROJECT, "--generate-manifest", out, "--fail-on", "medium")
    assert r.returncode == 1
    assert r.stdout.startswith("# Salesforce metadata inventory") and "package.xml written to" in r.stdout
    assert call(S, "--path", SAMPLE, "--fail-on", "high").returncode == 0
    h = run_cli("ey-sf-metadata-inventory", "sf_inventory.py", "--help")
    assert h.returncode == 0 and "examples:" in h.stdout and "--changed-since" in h.stdout
    assert call(S, "--path", SAMPLE, "--format", "sarif").returncode == 2  # not a scanner: md/json only


def test_helpers():
    assert S.kebab_to_camel("child-card") == "childCard" and S.kebab_to_camel("x") == "x"
    assert S.api_version("<a><apiVersion> 61.0 </apiVersion></a>") == ("61.0", True)
    assert S.api_version("<a>") == (None, False) and S.api_version("<a/>") == (None, True)
    assert S._num("bad") == 0.0


def test_golden_sample(monkeypatch, deterministic):
    golden = HERE / "golden/sample.json"
    monkeypatch.chdir(SAMPLE)
    rep = inv(".")
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
