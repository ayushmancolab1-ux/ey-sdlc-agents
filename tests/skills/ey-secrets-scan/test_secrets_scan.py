"""ey-secrets-scan: one positive and one negative fixture per rule; fixtures are built at runtime
so no secret-looking literal is ever committed (keeps push protection and our own validator green)."""
import json
import re

import pytest

from tests.conftest import ROOT
from tests.skills.conftest import call, git_commit, git_init, load_script, run_cli

S = load_script("ey-secrets-scan", "secrets_scan.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
J = "".join  # assemble secrets from fragments


def body(n, alphabet="aB3dE5gH7jK9mN1pQ2sT4vW6yZ8"):
    return (alphabet * 10)[:n]


POSITIVE = {
    "EY-SEC-001": f'key = "{J(["AK", "IA"])}{body(16, "QWERTYUIOPASDFGH")}"',
    "EY-SEC-002": f'aws_secret_access_key = "{body(40)}"',
    "EY-SEC-003": f"DefaultEndpointsProtocol=https;AccountName=x;{J(['Account', 'Key='])}{body(86)}==;",
    "EY-SEC-004": '"private_key_id": "' + "a1b2c3d4e5" * 4 + '"',
    "EY-SEC-005": f"token: {J(['gh', 'p_'])}{body(36)}",
    "EY-SEC-006": f"{J(['gl', 'pat-'])}{body(20)}",
    "EY-SEC-007": f"SLACK={J(['xo', 'xb-'])}1234567890-abcdefghij",
    "EY-SEC-008": f"stripe = '{J(['sk', '_live_'])}{body(24)}'",
    "EY-SEC-009": f"auth: {J(['ey', 'J'])}{body(12)}.{J(['ey', 'J'])}{body(14)}.{body(20)}",
    "EY-SEC-010": J(["-----BEGIN RSA ", "PRIVATE KEY-----"]),
    "EY-SEC-011": "DATABASE_URL=postgres://admin:" + body(12) + "@db.internal:5432/app",
    "EY-SEC-012": "jdbc:sqlserver://h;database=d;user=u;" + J(["pass", "word="]) + body(10) + ";",
    "EY-SEC-013": "sid=" + J(["00", "D"]) + "5g000004" + "AbCdE" + "!" + body(50),
    "EY-SEC-014": f'client_secret = "{body(24)}"',
}
NEGATIVE = {
    "EY-SEC-001": 'key = "AKIA_NOT_A_KEY"',
    "EY-SEC-002": 'aws_region = "eu-west-1"',
    "EY-SEC-003": "AccountKey=${STORAGE_KEY}",
    "EY-SEC-004": '"private_key_id": "${GCP_KEY_ID}"',
    "EY-SEC-005": "gh_pages branch",
    "EY-SEC-006": "glpat-short",
    "EY-SEC-007": "xoxb-",
    "EY-SEC-008": "sk_test_ is fine in docs",
    "EY-SEC-009": "eyJhbGciOi is a header prefix only",
    "EY-SEC-010": "-----BEGIN PUBLIC KEY-----",
    "EY-SEC-011": "https://example.com/path@v1",
    "EY-SEC-012": "jdbc:sqlserver://h;password=${DB_PASSWORD};",
    "EY-SEC-013": "00D000000000000",
    "EY-SEC-014": 'password = "changeme"',
}


@pytest.mark.parametrize("rule", sorted(POSITIVE))
def test_rule_positive(rule):
    found = {f["rule"] for f in S.scan_text(POSITIVE[rule], "f.txt", 3.5)}
    assert rule in found


@pytest.mark.parametrize("rule", sorted(NEGATIVE))
def test_rule_negative(rule):
    found = {f["rule"] for f in S.scan_text(NEGATIVE[rule], "f.txt", 3.5)}
    assert rule not in found


def test_low_entropy_generic_ignored_and_no_double_report():
    assert S.scan_text('api_key = "aaaaaaaaaaaa"', "f", 3.5) == []
    fs = S.scan_text(f'token = "{J(["gh", "p_"])}{body(36)}"', "f", 3.5)
    assert [f["rule"] for f in fs] == ["EY-SEC-005"]


def test_rules_reference_matches_script():
    ref = (ROOT / "toolkits/security-compliance/ey-secrets-scan/references/rules.md").read_text()
    assert set(re.findall(r"\| (EY-SEC-\d{3}) \|", ref)) == {r[0] for r in S.RULES}


def _repo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src/config.py").write_text("\n".join([POSITIVE["EY-SEC-001"], POSITIVE["EY-SEC-014"], "x = 1"]))
    (tmp_path / "test").mkdir()
    (tmp_path / "test/fixture.txt").write_text(POSITIVE["EY-SEC-009"])
    (tmp_path / "bin.dat").write_bytes(b"\0" + POSITIVE["EY-SEC-005"].encode())
    (tmp_path / "big.txt").write_text("x" * 10 + "\n" + "y" * 6000)
    return tmp_path


def test_cli_json_schema_redaction_and_exit_codes(tmp_path, deterministic):
    repo = _repo(tmp_path)
    r = run_cli("ey-secrets-scan", "secrets_scan.py", "--path", repo, "--format", "json", "--fail-on", "high")
    assert r.returncode == 1, r.stderr
    rep = json.loads(r.stdout)
    import jsonschema
    jsonschema.validate(rep, SCHEMA)
    assert rep["summary"]["files_scanned"] == 3 and rep["summary"]["findings"] == 3
    assert rep["generated_at"] == "2023-11-14T22:13:20Z"
    secret = POSITIVE["EY-SEC-001"].split('"')[1]
    assert secret not in r.stdout and secret[4:] not in r.stdout  # never the full value
    f = next(x for x in rep["findings"] if x["rule"] == "EY-SEC-001")
    assert f["file"] == "src/config.py" and f["line"] == 1 and f["match"].startswith("AKIA")
    assert call(S, "--path", repo, "--fail-on", "critical").returncode == 0


def test_allowlist_paths_rules_fingerprints(tmp_path):
    repo = _repo(tmp_path)
    first = json.loads(call(S, "--path", repo, "--format", "json").stdout)
    fp = next(f["fingerprint"] for f in first["findings"] if f["rule"] == "EY-SEC-014")
    (repo / ".ey-agents").mkdir()
    (repo / ".ey-agents/secrets-allowlist.yaml").write_text(
        f'paths: ["test/**"]\nrules: [EY-SEC-001]\nfingerprints: ["{fp}"]\n')
    rep = json.loads(call(S, "--path", repo, "--format", "json").stdout)
    assert rep["findings"] == [] and rep["summary"]["suppressed"] == 3


def test_bad_allowlist_and_args(tmp_path):
    (tmp_path / ".ey-agents").mkdir()
    (tmp_path / ".ey-agents/secrets-allowlist.yaml").write_text("paths: [unclosed\n")
    assert call(S, "--path", tmp_path).returncode == 2
    assert call(S, "--path", tmp_path / "nope").returncode == 2
    assert call(S, "--path", ".", "--history", "-1").returncode == 2


def test_history_mode_finds_removed_secret(tmp_path):
    git_init(tmp_path)
    (tmp_path / "app.env").write_text("ok=1\n" + POSITIVE["EY-SEC-008"] + "\n")
    git_commit(tmp_path, "add")
    (tmp_path / "app.env").write_text("ok=1\n")
    git_commit(tmp_path, "remove")
    now = json.loads(call(S, "--path", tmp_path, "--format", "json").stdout)
    assert now["findings"] == []
    r = call(S, "--path", tmp_path, "--history", "5", "--format", "json")
    hist = json.loads(r.stdout)["findings"]
    assert [(f["rule"], f["file"], f["line"]) for f in hist] == [("EY-SEC-008", "app.env", 2)]
    assert len(hist[0]["commit"]) == 12


def test_history_requires_git_repo(tmp_path):
    assert call(S, "--path", tmp_path, "--history", "3").returncode == 2


def test_markdown_and_sarif(tmp_path):
    repo = _repo(tmp_path)
    md = call(S, "--path", repo).stdout
    assert md.startswith("# Secrets scan") and "| Severity | Rule | Location | Message | Match |" in md
    out = tmp_path / "s.sarif"
    call(S, "--path", repo, "--format", "sarif", "--output", out)
    sarif = json.loads(out.read_text())
    assert sarif["runs"][0]["results"][0]["partialFingerprints"]["primaryLocationLineHash"]


def test_help_and_in_process_main(tmp_path, capsys):
    r = run_cli("ey-secrets-scan", "secrets_scan.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "allowlist" in r.stdout
    assert S.main(["--path", str(_repo(tmp_path)), "--format", "json", "--quiet"]) == 0
    assert json.loads(capsys.readouterr().out)["tool"] == "ey-secrets-scan"


def test_entropy():
    assert S.entropy("") == 0.0 and S.entropy("aaaa") == 0.0 and S.entropy("abcd") == 2.0


def _golden_report(tmp_path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    repo = _repo(tmp_path)
    monkeypatch.chdir(repo)
    r = call(S, "--path", ".", "--format", "json")
    return json.loads(r.stdout)


def test_golden_sample(tmp_path, monkeypatch):
    golden = ROOT / "tests/skills/ey-secrets-scan/golden/sample.json"
    rep = _golden_report(tmp_path, monkeypatch)
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
