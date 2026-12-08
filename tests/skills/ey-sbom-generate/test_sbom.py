"""ey-sbom-generate: CycloneDX 1.5 structure, determinism, output files and the licence summary."""
import json
import re
import shutil
from pathlib import Path

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import SAMPLES, call, load_script, run_cli

S = load_script("ey-sbom-generate", "sbom.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
FIXTURE = Path(__file__).parent / "fixtures" / "mixed"


@pytest.fixture
def repo(tmp_path):
    dest = tmp_path / "mixed"
    shutil.copytree(FIXTURE, dest)
    return dest


def _report(*args):
    r = call(S, *args, "--format", "json")
    assert r.returncode == 0, r.stderr
    rep = json.loads(r.stdout)
    jsonschema.validate(rep, SCHEMA)
    return rep


def test_cyclonedx_document_structure(repo, deterministic):
    rep = _report("--path", repo)
    bom = rep["artifacts"]["cyclonedx"]
    assert (bom["bomFormat"], bom["specVersion"], bom["version"]) == ("CycloneDX", "1.5", 1)
    assert re.fullmatch(r"urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                        bom["serialNumber"])
    assert bom["metadata"]["timestamp"] == "2023-11-14T22:13:20Z"
    assert bom["metadata"]["component"] == {"type": "application", "bom-ref": "root-application", "name": "mixed"}
    comps = bom["components"]
    refs = [c["bom-ref"] for c in comps]
    assert refs == sorted(refs) and len(set(refs)) == len(refs) == 9
    by = {c["name"]: c for c in comps}
    assert by["jackson-databind"]["group"] == "com.fasterxml.jackson.core"
    assert by["jackson-databind"]["purl"] == "pkg:maven/com.fasterxml.jackson.core/jackson-databind@2.9.8"
    assert by["junit-jupiter"]["scope"] == "optional" and by["lodash"]["scope"] == "required"
    assert by["left-pad"]["scope"] == "optional" and "group" not in by["lodash"]
    assert by["lodash"]["licenses"] == [{"license": {"id": "MIT"}}]
    assert by["@acme/ui-kit"]["licenses"] == [{"expression": "(MIT OR Apache-2.0)"}]
    assert by["@acme/ui-kit"]["purl"] == "pkg:npm/%40acme/ui-kit@2.1.0"
    assert by["left-pad"]["licenses"] == [{"license": {"name": "WTFPL-ish"}}]
    assert "licenses" not in by["requests"] and by["requests"]["version"] == "2.19.0"
    # ranges and missing versions: no version field, constraint kept as a property
    assert "version" not in by["flask"]
    assert {"name": "ey:version-constraint", "value": ">=2.0"} in by["flask"]["properties"]
    assert "version" not in by["six"] and by["six"]["bom-ref"] == "pkg:pypi/six#unversioned"
    assert {"name": "ey:source", "value": "pom.xml"} in by["slf4j-api"]["properties"]
    assert rep["summary"]["by_scope"] == {"optional": 2, "required": 7}
    assert rep["summary"]["licences"] == {"(MIT OR Apache-2.0)": 1, "MIT": 1, "WTFPL-ish": 1}
    assert rep["summary"]["unknown_licences"] == 6 and rep["findings"] == []


def test_raw_file_is_byte_identical_and_serial_is_content_based(repo, tmp_path, monkeypatch):
    monkeypatch.delenv("SOURCE_DATE_EPOCH", raising=False)
    a, b, c = tmp_path / "a.json", tmp_path / "b.json", tmp_path / "c.json"
    call(S, "--path", repo, "--cyclonedx", a, "--timestamp", "2024-01-01T00:00:00Z", "--quiet")
    call(S, "--path", repo, "--cyclonedx", b, "--timestamp", "2024-01-01T00:00:00Z", "--quiet")
    assert a.read_bytes() == b.read_bytes()
    call(S, "--path", repo, "--cyclonedx", c, "--timestamp", "2025-06-01T00:00:00Z", "--quiet")
    serial = json.loads(a.read_text())["serialNumber"]
    assert json.loads(c.read_text())["serialNumber"] == serial
    (repo / "requirements.txt").write_text("requests==2.31.0\n")
    assert _report("--path", repo)["summary"]["serial_number"] != serial


@pytest.mark.parametrize("value,expected", [
    ("2024-01-01T00:00:00Z", "2024-01-01T00:00:00Z"),
    ("2024-01-01T02:30:00+02:00", "2024-01-01T00:30:00Z"),
    ("2024-01-01T00:00:00.123456", "2024-01-01T00:00:00Z"),
    ("2024-01-01", "2024-01-01T00:00:00Z"),
])
def test_parse_timestamp(value, expected):
    assert S.parse_timestamp(value) == expected


def test_timestamp_defaults_and_errors(repo, deterministic):
    assert S.parse_timestamp(None) == "2023-11-14T22:13:20Z"  # SOURCE_DATE_EPOCH
    r = call(S, "--path", repo, "--timestamp", "yesterday")
    assert r.returncode == 2 and "ISO 8601" in r.stderr


@pytest.mark.parametrize("lic,expected", [
    (None, None), ("", None), ("MIT", [{"license": {"id": "MIT"}}]),
    ("Apache-2.0 WITH LLVM-exception", [{"expression": "Apache-2.0 WITH LLVM-exception"}]),
    ("Custom License", [{"license": {"name": "Custom License"}}]),
])
def test_licenses(lic, expected):
    assert S.licenses(lic) == expected


def test_no_file_written_by_default(repo):
    before = sorted(p.name for p in repo.iterdir())
    call(S, "--path", repo)
    call(S, "--path", repo, "--format", "json")
    assert sorted(p.name for p in repo.iterdir()) == before


def test_cyclonedx_flag_defaults_to_sbom_under_path(repo, deterministic):
    rep = _report("--path", repo, "--cyclonedx")
    raw = (repo / "sbom.cdx.json").read_text()
    assert rep["summary"]["cyclonedx_file"] == "sbom.cdx.json"
    assert json.loads(raw) == rep["artifacts"]["cyclonedx"]
    assert _report("--path", repo, "--cyclonedx")["artifacts"]["cyclonedx"]["components"]  # file is not a manifest


def test_cyclonedx_outside_path_is_reported_as_given(repo, tmp_path):
    out = tmp_path / "out" / "app.cdx.json"
    rep = _report("--path", repo, "--cyclonedx", out)
    assert out.is_file() and rep["summary"]["cyclonedx_file"] == out.as_posix()


def test_save_writes_sbom_and_report(repo, deterministic):
    r = call(S, "--path", repo, "--save", "--format", "json")
    assert r.returncode == 0
    assert (repo / "sbom.cdx.json").is_file()
    saved = list((repo / ".ey-agents/reports/ey-sbom-generate").glob("*.json"))
    assert len(saved) == 1 and json.loads(saved[0].read_text())["tool"] == "ey-sbom-generate"


def test_markdown_licence_summary(repo):
    md = call(S, "--path", repo).stdout
    assert md.startswith("# SBOM licence summary")
    assert "| Licence | Components |" in md and "| (MIT OR Apache-2.0) | 1 |" in md
    assert "Licences known for 3, unknown for 6" in md and "not written" in md
    assert "## Components with no licence data" in md and "`pkg:pypi/six` (requirements.txt)" in md


def test_markdown_truncates_unknowns_and_reports_parse_errors(tmp_path):
    (tmp_path / "requirements.txt").write_text("".join(f"pkg{i}==1.0.{i}\n" for i in range(55)))
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad/package-lock.json").write_text("{broken")
    md = call(S, "--path", tmp_path).stdout
    assert "and 5 more" in md and "Could not parse: bad/package-lock.json" in md and "| Licence |" not in md


def test_sample_repos(tmp_path, deterministic):
    java = _report("--path", SAMPLES / "java-spring")["artifacts"]["cyclonedx"]["components"]
    assert [c["purl"] for c in java] == [
        "pkg:maven/com.fasterxml.jackson.core/jackson-databind@2.9.8",
        "pkg:maven/org.junit.jupiter/junit-jupiter@5.10.1",
        "pkg:maven/org.springframework.boot/spring-boot-starter-web@3.2.0"]
    ts = _report("--path", SAMPLES / "ts-react")
    assert ts["summary"]["components"] == 5 and ts["summary"]["licences"] == {"MIT": 4, "Apache-2.0": 1}
    assert not (SAMPLES / "ts-react/sbom.cdx.json").exists()


def test_nested_manifests_use_posix_paths(tmp_path):
    (tmp_path / "svc" / "py").mkdir(parents=True)
    (tmp_path / "svc/py/requirements.txt").write_text("requests==2.31.0\n")
    comp = _report("--path", tmp_path)["artifacts"]["cyclonedx"]["components"][0]
    assert comp["properties"] == [{"name": "ey:source", "value": "svc/py/requirements.txt"}]


def test_help_and_usage_errors(tmp_path):
    r = run_cli("ey-sbom-generate", "sbom.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "--cyclonedx" in r.stdout and "exit codes:" in r.stdout
    assert call(S, "--path", tmp_path / "missing").returncode == 2
    assert call(S, "--path", tmp_path, "--format", "sarif").returncode == 2


def test_golden_sample(repo, monkeypatch, deterministic):
    monkeypatch.chdir(repo)
    rep = json.loads(call(S, "--path", ".", "--format", "json").stdout)
    golden = ROOT / "tests/skills/ey-sbom-generate/golden/sample.json"
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
