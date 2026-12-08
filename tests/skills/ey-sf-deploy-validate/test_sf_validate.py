"""ey-sf-deploy-validate: org safety gate, validate-output parsing and token scrubbing, driven by a fake `sf`
executable that returns canned JSON. Tokens are assembled at runtime so none is ever committed."""
import json
import re
import sys

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import SAMPLES, call, load_script, run_cli

S = load_script("ey-sf-deploy-validate", "sf_validate.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
HERE = ROOT / "tests/skills/ey-sf-deploy-validate"
FIX = HERE / "fixtures"
SAMPLE = SAMPLES / "salesforce-dx"
TOKEN = "".join(["00", "D5g0000012AbC", "!", "AQ" * 30])  # session-ID shaped, built from fragments
SECRET_TAIL = TOKEN[4:]

FAKE_SF = r'''
import os, sys
d = os.environ["FAKE_SF_DIR"]
a = sys.argv[1:]
with open(os.path.join(d, "calls.log"), "a") as fh:
    fh.write(" ".join(a) + "\n")
key = "org" if a[:2] == ["org", "display"] else "validate" if a[:3] == ["project", "deploy", "validate"] else None
if key is None:
    sys.exit(9)
sys.stdout.write(open(os.path.join(d, key + ".json")).read())
rc = os.path.join(d, key + ".rc")
sys.exit(int(open(rc).read()) if os.path.exists(rc) else 0)
'''


def fake_sf(tmp_path, monkeypatch, org="org_sandbox.json", validate="validate_failure.json", org_text=None):
    d = tmp_path / "fakesf"
    d.mkdir(exist_ok=True)
    (d / "fake_sf.py").write_text(FAKE_SF)
    sh = d / "sf"
    sh.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{d / "fake_sf.py"}" "$@"\n')
    sh.chmod(0o755)
    (d / "sf.cmd").write_text(f'@"{sys.executable}" "{d / "fake_sf.py"}" %*\n')
    text = org_text if org_text is not None else (FIX / org).read_text()
    (d / "org.json").write_text(text.replace("__TOKEN__", TOKEN))
    (d / "validate.json").write_text((FIX / validate).read_text() if validate.endswith(".json") else validate)
    if validate == "validate_failure.json":
        (d / "validate.rc").write_text("1")
    monkeypatch.setenv("FAKE_SF_DIR", str(d))
    monkeypatch.setenv("PATH", str(d))
    return d


def run(*extra, path=SAMPLE):
    return call(S, "--path", path, "--target-org", "qa", "--source-dir", "force-app", *extra)


def calls(d):
    return (d / "calls.log").read_text().splitlines()


def test_failure_output_parsed(tmp_path, monkeypatch):
    d = fake_sf(tmp_path, monkeypatch)
    r = run("--format", "json", "--test-level", "RunSpecifiedTests", "--tests", "AccountServiceTest, OtherTest")
    assert r.returncode == 0, r.stderr
    rep = json.loads(r.stdout)
    jsonschema.validate(rep, SCHEMA)
    s = rep["summary"]
    assert s["success"] is False and s["status"] == "Failed" and s["validation_id"] == "0Af5g00000AbCdE"
    assert s["org"]["kind"] == "sandbox" and s["org"]["confirmed_by_user"] is False
    assert s["coverage_percent"] == 71.4 and s["classes_below_75"] == 1 and s["tests"] == ["AccountServiceTest",
                                                                                           "OtherTest"]
    got = {(f["rule"], f["file"], f["line"]) for f in rep["findings"]}
    assert got == {("EY-SFVAL-001", "force-app/main/default/classes/AccountService.cls", 12),
                   ("EY-SFVAL-002", None, None), ("EY-SFVAL-003", None, None), ("EY-SFVAL-004", None, None)}
    assert next(f for f in rep["findings"] if f["rule"] == "EY-SFVAL-002")["stack_trace"].startswith("Class.")
    assert rep["artifacts"]["coverage"][0] == {"name": "AccountService", "type": "Class", "percent": 60.0}
    log = calls(d)
    assert log[0] == "org display --target-org qa --json"
    assert log[1] == ("project deploy validate --target-org qa --source-dir force-app --test-level RunSpecifiedTests "
                      "--wait 30 --tests AccountServiceTest --tests OtherTest --json")
    assert not any("deploy start" in c or "quick" in c for c in log)
    assert call(S, "--path", SAMPLE, "--target-org", "qa", "--source-dir", "force-app",
                "--fail-on", "high").returncode == 1


def test_success_output(tmp_path, monkeypatch):
    fake_sf(tmp_path, monkeypatch, validate="validate_success.json")
    rep = json.loads(run("--format", "json", "--fail-on", "medium").stdout)
    assert rep["summary"]["success"] is True and rep["summary"]["coverage_percent"] == 90.0
    assert [(f["rule"], f["severity"], f["file"], f["line"]) for f in rep["findings"]] == [
        ("EY-SFVAL-001", "low", None, None)]  # a warning, not an error
    assert run("--fail-on", "medium").returncode == 0


def test_generic_error_without_details(tmp_path, monkeypatch):
    fake_sf(tmp_path, monkeypatch, validate='{"status": 1, "name": "NoSourceError", "message": "Nothing to deploy"}')
    rep = json.loads(run("--format", "json").stdout)
    assert [(f["rule"], f["message"]) for f in rep["findings"]] == [
        ("EY-SFVAL-005", "Validation failed: Nothing to deploy")]


@pytest.mark.parametrize("org,kind", [
    ({"isSandbox": True}, "sandbox"),
    ({"isScratch": True}, "scratch"),
    ({"devHubId": "00D000000000001"}, "scratch"),
    ({"instanceUrl": "https://x--uat.sandbox.my.salesforce.com"}, "sandbox"),
    ({"instanceUrl": "https://x-dev-ed.scratch.my.salesforce.com"}, "scratch"),
    ({"instanceUrl": "https://x.my.salesforce.com", "isSandbox": False}, "unconfirmed"),
    ({"instanceUrl": "https://evil.sandbox.my.salesforce.com.example.com"}, "unconfirmed"),
    ({}, "unconfirmed"),
])
def test_org_kind(org, kind):
    assert S.org_kind(org) == kind


def test_production_org_blocked_unless_confirmed(tmp_path, monkeypatch):
    d = fake_sf(tmp_path, monkeypatch, org="org_production.json")
    r = run()
    assert r.returncode == 2 and "--confirm-org-is-not-production" in r.stderr
    assert calls(d) == ["org display --target-org qa --json"]  # validate never ran
    r = run("--format", "json", "--confirm-org-is-not-production")
    rep = json.loads(r.stdout)
    assert rep["summary"]["org"] == {"alias": "qa", "username": "admin@example.invalid", "org_id": "00D5g0000099ZyXEAU",
                                     "instance_url": "https://example.my.salesforce.com", "kind": "unconfirmed",
                                     "confirmed_by_user": True}
    assert "EY-SFVAL-006" in {f["rule"] for f in rep["findings"]}


def test_tokens_never_printed(tmp_path, monkeypatch):
    fake_sf(tmp_path, monkeypatch)
    for fmt in ("json", "md"):
        r = run("--format", fmt)
        assert SECRET_TAIL not in r.stdout + r.stderr
    out = tmp_path / "r.json"
    run("--format", "json", "--output", out)
    assert SECRET_TAIL not in out.read_text()
    fake_sf(tmp_path, monkeypatch, org_text=f"not json; token {TOKEN}")  # error path echoes sf output
    r = run()
    assert r.returncode == 2 and SECRET_TAIL not in r.stdout + r.stderr and "redacted" in r.stderr


def test_scrub_recursive():
    doc = {"result": {"accessToken": TOKEN, "nested": [{"session_id": "x", "refreshToken": "y", "ok": 1}],
                      "note": f"auth {TOKEN} used", "SFDX_AUTH_URL": "force://z"}}
    clean = S.scrub(doc)
    assert clean["result"]["accessToken"] == "[redacted]"
    assert clean["result"]["nested"] == [{"session_id": "[redacted]", "refreshToken": "[redacted]", "ok": 1}]
    assert clean["result"]["SFDX_AUTH_URL"] == "[redacted]" and SECRET_TAIL not in json.dumps(clean)
    assert doc["result"]["accessToken"] == TOKEN  # input not mutated


def test_org_display_failure_and_usage_errors(tmp_path, monkeypatch):
    fake_sf(tmp_path, monkeypatch, org_text='{"status": 1, "name": "NamedOrgNotFoundError", "message": "No auth"}')
    r = run()
    assert r.returncode == 2 and "No auth" in r.stderr
    assert run("--test-level", "RunSpecifiedTests").returncode == 2           # tests missing
    assert run("--tests", "A").returncode == 2                                # tests without RunSpecifiedTests
    assert run("--wait", "0").returncode == 2
    assert call(S, "--path", SAMPLE, "--target-org", "qa", "--manifest", "nope.xml").returncode == 2
    assert call(S, "--path", SAMPLE, "--target-org", "qa").returncode == 2    # neither --manifest nor --source-dir
    assert call(S, "--path", SAMPLE, "--source-dir", "force-app").returncode == 2  # no --target-org


def test_sf_missing_exit_3(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    r = run()
    assert r.returncode == 3 and "sf" in r.stderr


def test_markdown_and_manifest(tmp_path, monkeypatch):
    d = fake_sf(tmp_path, monkeypatch)
    (tmp_path / "package.xml").write_text("<Package/>")
    md = call(S, "--path", tmp_path, "--target-org", "qa", "--manifest", "package.xml", "--test-level",
              "NoTestRun").stdout
    assert md.startswith("# Salesforce deploy validation") and "FAILED" in md and "No real deployment" in md
    assert "--manifest package.xml --test-level NoTestRun" in calls(d)[-1]


def test_never_calls_deploy_start_and_help():
    src = (ROOT / "toolkits/salesforce/ey-sf-deploy-validate/scripts/sf_validate.py").read_text()
    assert not re.search(r"""["']start["']""", src) and "quick" not in src
    h = run_cli("ey-sf-deploy-validate", "sf_validate.py", "--help")
    assert h.returncode == 0 and "examples:" in h.stdout and "--confirm-org-is-not-production" in h.stdout


def test_rules_reference_matches_script():
    ref = (ROOT / "toolkits/salesforce/ey-sf-deploy-validate/references/validate-output.md").read_text()
    table = {m[0]: m[1:] for m in re.findall(r"^\| (EY-SFVAL-\d{3}) \| ([^|]+?) \| (\w+) \|", ref, re.M)}
    assert table == {rid: (title, sev) for rid, title, sev in S.RULES}


def test_golden_sample(tmp_path, monkeypatch, deterministic):
    golden = HERE / "golden/sample.json"
    fake_sf(tmp_path, monkeypatch)
    monkeypatch.chdir(SAMPLE)
    r = call(S, "--path", ".", "--target-org", "qa", "--source-dir", "force-app", "--test-level",
             "RunSpecifiedTests", "--tests", "AccountServiceTest", "--format", "json")
    rep = json.loads(r.stdout)
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
