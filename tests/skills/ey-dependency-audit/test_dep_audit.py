"""ey-dependency-audit: the OSV HTTP function is always monkeypatched; these tests never touch the network."""
import io
import json
import os
import shutil
import time
import urllib.error
from pathlib import Path

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import call, load_script, run_cli

S = load_script("ey-dependency-audit", "dep_audit.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
FIXTURE = Path(__file__).parent / "fixtures" / "mixed"

VULNS = {
    "GHSA-35jh-r3h4-6jhm": {
        "id": "GHSA-35jh-r3h4-6jhm", "aliases": ["CVE-2021-23337"], "summary": "Command injection in lodash",
        "severity": [{"type": "CVSS_V3", "score": "CVSS:3.1/AV:N/AC:L/PR:H/UI:N/S:U/C:H/I:H/A:H"}],
        "affected": [{"package": {"ecosystem": "npm", "name": "lodash"},
                      "ranges": [{"type": "SEMVER", "events": [{"introduced": "0"}, {"fixed": "4.17.21"}]}]}]},
    "GHSA-mx7p-6679-8g3q": {
        "id": "GHSA-mx7p-6679-8g3q", "aliases": ["CVE-2019-12384", "OTHER-1"], "summary": "Polymorphic typing",
        "database_specific": {"severity": "CRITICAL"},
        "affected": [{"package": {"ecosystem": "Maven", "name": "com.fasterxml.jackson.core:jackson-databind"},
                      "ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "2.9.0"}, {"fixed": "2.9.9.1"}]}]}]},
    "PYSEC-2018-28": {
        "id": "PYSEC-2018-28", "aliases": ["CVE-2018-18074"],
        "details": "Requests sends Authorization headers on redirect.\nMore text.",
        "affected": [{"package": {"ecosystem": "PyPI", "name": "requests"},
                      "ranges": [{"type": "ECOSYSTEM",
                                  "events": [{"introduced": "0"}, {"last_affected": "2.19.1"}]}]}]},
}
HITS = {"lodash": ["GHSA-35jh-r3h4-6jhm"], "com.fasterxml.jackson.core:jackson-databind": ["GHSA-mx7p-6679-8g3q"],
        "requests": ["PYSEC-2018-28"]}


class FakeOSV:
    def __init__(self):
        self.calls = []

    def __call__(self, method, url, body=None, timeout=30):
        self.calls.append((method, url))
        if method == "POST":
            return {"results": [{"vulns": [{"id": i} for i in HITS.get(q["package"]["name"], [])]}
                                if q["package"]["name"] in HITS else {} for q in body["queries"]]}
        return VULNS[url.rsplit("/", 1)[1]]


@pytest.fixture
def osv(monkeypatch):
    fake = FakeOSV()
    monkeypatch.setattr(S, "http_json", fake)
    return fake


@pytest.fixture
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network used")
    monkeypatch.setattr(S, "http_json", boom)


@pytest.fixture
def repo(tmp_path):
    dest = tmp_path / "mixed"
    shutil.copytree(FIXTURE, dest)
    return dest


def _json(*args):
    r = call(S, *args, "--format", "json")
    return r, json.loads(r.stdout) if r.stdout else None


# ---------------- pinning rules ----------------
def test_offline_inventory_and_pin_rules(repo, no_network):
    r, rep = _json("--path", repo, "--offline")
    assert r.returncode == 0, r.stderr
    jsonschema.validate(rep, SCHEMA)
    assert rep["summary"]["components"] == 9 and rep["summary"]["offline"] is True
    assert rep["summary"]["manifests"] == ["package-lock.json", "pom.xml", "requirements.txt"]
    rules = {(f["rule"], f["package"]) for f in rep["findings"]}
    assert rules == {("EY-DEP-002", "flask"), ("EY-DEP-003", "six"), ("EY-DEP-003", "org.slf4j:slf4j-api")}
    inv = {c["name"]: c for c in rep["artifacts"]["inventory"]}
    assert inv["lodash"]["version"] == "4.17.20" and inv["lodash"]["license"] == "MIT"  # lockfile beats package.json


def test_pinned_packages_raise_no_pin_findings(tmp_path, no_network):
    (tmp_path / "requirements.txt").write_text("requests==2.31.0\n")
    _, rep = _json("--path", tmp_path, "--offline")
    assert rep["findings"] == [] and rep["summary"]["pinned"] == 1


def test_fail_on_exit_codes(repo, no_network):
    assert call(S, "--path", repo, "--offline", "--fail-on", "low").returncode == 1
    assert call(S, "--path", repo, "--offline", "--fail-on", "medium").returncode == 0


# ---------------- OSV ----------------
def test_vulnerabilities_from_osv(repo, osv):
    r, rep = _json("--path", repo, "--fail-on", "high")
    assert r.returncode == 1, r.stderr
    jsonschema.validate(rep, SCHEMA)
    vulns = {f["advisory"]: f for f in rep["findings"] if f["rule"] == "EY-DEP-001"}
    assert set(vulns) == set(VULNS)
    lo = vulns["GHSA-35jh-r3h4-6jhm"]
    assert lo["severity"] == "high" and lo["cvss_score"] == 7.2 and lo["aliases"] == ["CVE-2021-23337"]
    assert lo["fixed_versions"] == ["4.17.21"] and lo["affected"] == [">=0, <4.17.21"]
    assert lo["file"] == "package-lock.json" and "4.17.21" in lo["recommendation"]
    ja = vulns["GHSA-mx7p-6679-8g3q"]
    assert ja["severity"] == "critical" and ja["aliases"] == ["CVE-2019-12384"] and ja["file"] == "pom.xml"
    rq = vulns["PYSEC-2018-28"]
    assert rq["severity"] == "medium" and rq["confidence"] == "low" and rq["fixed_versions"] == []
    assert rq["affected"] == [">=0, <=2.19.1"] and "No fixed version" in rq["recommendation"]
    assert "Authorization headers on redirect" in rq["message"] and "More text" not in rq["message"]
    assert rep["summary"]["vulnerable_components"] == 3 and rep["summary"]["advisories"] == 3
    # only exact versions are queried: 6 pinned of 9
    assert rep["summary"]["pinned"] == 6 and [c[0] for c in osv.calls].count("POST") == 1


def test_no_pinned_components_means_no_network(tmp_path, no_network):
    (tmp_path / "requirements.txt").write_text("flask>=2\n")
    assert call(S, "--path", tmp_path).returncode == 0


def test_batches_of_batch_size(repo, osv, monkeypatch):
    monkeypatch.setattr(S, "BATCH", 4)
    _json("--path", repo)
    assert [c[0] for c in osv.calls].count("POST") == 2  # 6 pinned packages in batches of 4


def test_network_error_exits_2_and_suggests_offline(repo, monkeypatch):
    def down(*a, **k):
        raise S.NetworkError("timed out")
    monkeypatch.setattr(S, "http_json", down)
    r = call(S, "--path", repo)
    assert r.returncode == 2 and "--offline" in r.stderr and "timed out" in r.stderr


def test_malformed_batch_response_exits_2(repo, monkeypatch):
    monkeypatch.setattr(S, "http_json", lambda *a, **k: {"results": []})
    assert call(S, "--path", repo).returncode == 2


def test_cache_hit_expiry_and_corruption(repo, osv, tmp_path):
    cache = tmp_path / "cache"
    _json("--path", repo, "--cache-dir", cache)
    first = len(osv.calls)
    assert first == 4 and len(list(cache.glob("*.json"))) == 4
    _, rep = _json("--path", repo, "--cache-dir", cache)
    assert len(osv.calls) == first and rep["summary"]["advisories"] == 3  # all served from cache
    files = sorted(cache.glob("*.json"))
    old = time.time() - S.CACHE_TTL - 10
    os.utime(files[0], (old, old))
    files[1].write_text("{not json")
    _json("--path", repo, "--cache-dir", cache)
    assert len(osv.calls) == first + 2


def test_http_json_uses_urllib(monkeypatch):
    seen = {}

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout):
        seen.update(url=req.full_url, method=req.get_method(), timeout=timeout, body=req.data)
        return Resp(b'{"ok": true}')

    monkeypatch.setattr(S.urllib.request, "urlopen", fake_urlopen)
    assert S.http_json("POST", S.OSV_BATCH, {"queries": []}) == {"ok": True}
    assert seen == {"url": S.OSV_BATCH, "method": "POST", "timeout": 30, "body": b'{"queries": []}'}

    def refused(req, timeout):
        raise urllib.error.URLError("connection refused")
    monkeypatch.setattr(S.urllib.request, "urlopen", refused)
    with pytest.raises(S.NetworkError, match="connection refused"):
        S.http_json("GET", S.OSV_VULN + "X")


# ---------------- severity mapping ----------------
@pytest.mark.parametrize("vector,score", [
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", 9.8),
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H", 10.0),
    ("CVSS:3.0/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:N/A:N", 5.9),
    ("CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:C/C:L/I:N/A:N", 3.8),
    ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N", 0.0),
    ("CVSS:3.1/AV:N/AC:L", None),
    ("CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N", None),
])
def test_cvss3_score(vector, score):
    assert S.cvss3_score(vector) == score


@pytest.mark.parametrize("score,sev", [(9.0, "critical"), (8.9, "high"), (7.0, "high"), (6.9, "medium"),
                                       (4.0, "medium"), (3.9, "low"), (0.0, "low")])
def test_bucket(score, sev):
    assert S.bucket(score) == sev


def test_severity_sources():
    assert S.severity_of({"severity": [{"type": "CVSS_V3", "score": "5.5"}]}) == ("medium", 5.5, "high")
    assert S.severity_of({"affected": [{"severity": [{"score": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"}]}]}) \
        == ("critical", 9.8, "high")
    assert S.severity_of({"database_specific": {"severity": "MODERATE"}}) == ("medium", None, "high")
    assert S.severity_of({"affected": [{"database_specific": {"severity": "LOW"}}]}) == ("low", None, "high")
    assert S.severity_of({"severity": [{"type": "CVSS_V4", "score": "CVSS:4.0/AV:N"}]}) == ("medium", None, "low")


def test_affected_ranges_open_ended_and_fallback():
    vuln = {"affected": [{"package": {"ecosystem": "npm", "name": "other"},
                          "ranges": [{"events": [{"introduced": "1.0.0"}]}]}]}
    comp = {"ecosystem": "npm", "name": "lodash"}
    assert S.affected_for(vuln, comp) == ([">=1.0.0"], [])  # no package match: all entries are used


def test_go_versions_drop_v_prefix():
    assert S.query_version({"ecosystem": "Go", "version": "v1.2.3"}) == "1.2.3"
    assert S.query_version({"ecosystem": "npm", "version": "1.2.3"}) == "1.2.3"


# ---------------- CLI, formats, paths ----------------
def test_help_lists_examples_and_network():
    r = run_cli("ey-dependency-audit", "dep_audit.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "--offline" in r.stdout and "exit codes:" in r.stdout


def test_usage_errors(tmp_path):
    assert call(S, "--path", tmp_path / "missing").returncode == 2
    assert call(S, "--format", "xml").returncode == 2


def test_markdown_sarif_and_nested_posix_paths(tmp_path, osv):
    nested = tmp_path / "services" / "api"
    nested.mkdir(parents=True)
    (nested / "requirements.txt").write_text("requests==2.19.0\nflask\n")
    md = call(S, "--path", tmp_path).stdout
    assert md.startswith("# Dependency audit") and "`services/api/requirements.txt`" in md and "PYSEC-2018-28" in md
    out = tmp_path / "deps.sarif"
    call(S, "--path", tmp_path, "--format", "sarif", "--output", out)
    sarif = json.loads(out.read_text())
    uris = {loc["physicalLocation"]["artifactLocation"]["uri"] for res in sarif["runs"][0]["results"]
            for loc in res["locations"]}
    assert uris == {"services/api/requirements.txt"} and "\\" not in json.dumps(sarif)


def test_offline_markdown_and_parse_errors(tmp_path, no_network):
    (tmp_path / "package-lock.json").write_text("{broken")
    md = call(S, "--path", tmp_path, "--offline").stdout
    assert "Offline mode" in md and "Could not parse: package-lock.json" in md


def test_golden_sample(repo, osv, monkeypatch, deterministic):
    monkeypatch.chdir(repo)
    rep = json.loads(call(S, "--path", ".", "--format", "json").stdout)
    golden = ROOT / "tests/skills/ey-dependency-audit/golden/sample.json"
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
