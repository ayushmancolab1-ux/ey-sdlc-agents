"""ey-release-notes: temp git repos with tags; fixed commit dates so SHAs (and the golden file) are stable."""
import json
import re
import subprocess

import pytest

from tests.conftest import ROOT
from tests.skills.conftest import call, git_init, load_script, run_cli

S = load_script("ey-release-notes", "release_notes.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
RX = re.compile(r"[A-Z]+-\d+")


@pytest.fixture(autouse=True)
def fixed_dates(monkeypatch):
    for k in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(k, "2024-03-01T12:00:00Z")


def commit(repo, msg, author="Alice", tag=None):
    (repo / "log.txt").open("a").write(msg + "\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", msg, "--author", f"{author} <{author.lower()}@example.invalid>"],
                   cwd=repo, check=True)
    if tag:
        subprocess.run(["git", "tag", tag], cwd=repo, check=True)


def make_repo(path, tag_head=False):
    git_init(path)
    commit(path, "chore: initial import", tag="v1.0.0")
    commit(path, "feat(api): add export endpoint PROJ-12", "Alice")
    commit(path, "fix: handle empty cart\n\nCloses PROJ-15", "bob")
    commit(path, "perf(db): index orders table", "Alice")
    commit(path, "feat!: drop v1 API\n\nBREAKING CHANGE: /v1 routes removed, use /v2 (PROJ-20)", "Carol")
    commit(path, "docs: update README", "Alice")
    commit(path, "Update stuff", "bob", tag="v1.1.0" if tag_head else None)
    return path


def report(*args):
    r = call(S, *args, "--format", "json")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# --- parsing: one positive and one negative per rule ----------------------------------------------
def test_conventional_positive_and_negative():
    c = S.parse_commit("a" * 40, "A", "feat(ui): add button", "", RX)
    assert (c["type"], c["scope"], c["subject"], c["breaking"]) == ("feat", "ui", "add button", False)
    for subject in ("Update stuff", "wip: thing", "feat:missing space", "Merge branch 'x'"):
        assert S.parse_commit("b" * 40, "A", subject, "", RX)["type"] is None


def test_breaking_bang_and_footer_positive_and_negative():
    assert S.parse_commit("c" * 40, "A", "refactor(core)!: rename", "", RX)["breaking"]
    footer = S.parse_commit("d" * 40, "A", "fix: x", "body\n\nBREAKING-CHANGE: config moved", RX)
    assert footer["breaking"] and footer["notes"] == ["config moved"]
    assert not S.parse_commit("e" * 40, "A", "fix: x", "mentions breaking change casually", RX)["breaking"]
    assert not S.parse_commit("e" * 40, "A", "Oops", "BREAKING CHANGE: ignored, not conventional", RX)["breaking"]


def test_issue_keys_and_links():
    c = S.parse_commit("f" * 40, "A", "feat: add PROJ-1 export", "Refs PROJ-2, PROJ-1", RX)
    assert c["issues"] == ["PROJ-1", "PROJ-2"]
    assert S.entry_md(c, RX, None) == "- add PROJ-1 export (PROJ-2) (fffffff)"
    linked = S.entry_md(c, RX, "https://t/{key}")
    assert "[PROJ-1](https://t/PROJ-1)" in linked and "([PROJ-2](https://t/PROJ-2))" in linked
    assert S.parse_commit("f" * 40, "A", "feat: lowercase proj-1", "", RX)["issues"] == []


# --- end to end -----------------------------------------------------------------------------------
def test_default_range_is_latest_tag_and_grouping(tmp_path):
    rep = report("--path", make_repo(tmp_path))
    import jsonschema
    jsonschema.validate(rep, SCHEMA)
    s = rep["summary"]
    assert s["from"] == "v1.0.0" and s["to"] == "HEAD" and s["version"] == "Unreleased" and s["date"] == "2024-03-01"
    assert (s["commits"], s["conventional"], s["non_conventional"], s["breaking"]) == (6, 5, 1, 1)
    assert s["by_section"] == {"Breaking changes": 1, "Features": 1, "Fixes": 1, "Performance": 1,
                               "Documentation": 1, "Other changes": 1}
    assert rep["artifacts"]["contributors"] == ["Alice", "bob", "Carol"]
    assert rep["artifacts"]["issues"] == ["PROJ-12", "PROJ-15", "PROJ-20"]
    assert [f["rule"] for f in rep["findings"]] == ["EY-RN-001"] and rep["findings"][0]["severity"] == "info"
    assert "example.invalid" not in json.dumps(rep)  # never emails


def test_markdown_is_changelog_section(tmp_path):
    md = call(S, "--path", make_repo(tmp_path), "--version-label", "1.1.0").stdout
    assert md.startswith("## 1.1.0 (2024-03-01)\n")
    order = [md.index(h) for h in ("### Breaking changes", "### Features", "### Fixes", "### Performance",
                                   "### Documentation", "### Other changes", "### Contributors")]
    assert order == sorted(order)
    assert "- drop v1 API — /v1 routes removed, use /v2 (PROJ-20) (" in md
    assert "- **api:** add export endpoint PROJ-12 (" in md and "- handle empty cart (PROJ-15) (" in md
    assert "initial import" not in md  # before --from


def test_tagged_head_gets_its_own_release(tmp_path):
    rep = report("--path", make_repo(tmp_path, tag_head=True), "--to", "v1.1.0")
    assert rep["summary"]["from"] == "v1.0.0" and rep["summary"]["version"] == "v1.1.0"
    assert rep["summary"]["commits"] == 6


def test_explicit_range_and_no_tags(tmp_path):
    repo = make_repo(tmp_path)
    rep = report("--path", repo, "--from", "HEAD~3", "--to", "HEAD~2")
    assert rep["summary"]["commits"] == 1 and rep["summary"]["by_section"] == {"Breaking changes": 1}
    subprocess.run(["git", "tag", "-d", "v1.0.0"], cwd=repo, check=True, capture_output=True)
    assert report("--path", repo)["summary"]["commits"] == 7 and report("--path", repo)["summary"]["from"] is None


def test_empty_range(tmp_path):
    repo = make_repo(tmp_path)
    subprocess.run(["git", "tag", "v2"], cwd=repo, check=True)
    rep = report("--path", repo, "--from", "v2")
    assert rep["summary"]["commits"] == 0 and rep["findings"] == []
    assert "No changes." in rep["artifacts"]["markdown"]


def test_issue_pattern_from_profile_and_flag(tmp_path):
    repo = make_repo(tmp_path)
    (repo / ".ey-agents").mkdir()
    (repo / ".ey-agents/profile.yaml").write_text('integrations: { issue_key_pattern: "PROJ-1\\\\d" }\n')
    assert report("--path", repo)["artifacts"]["issues"] == ["PROJ-12", "PROJ-15"]
    assert report("--path", repo, "--issue-pattern", "PROJ-20")["artifacts"]["issues"] == ["PROJ-20"]


def test_issue_url_template(tmp_path):
    md = call(S, "--path", make_repo(tmp_path), "--issue-url-template", "https://jira.example.com/browse/{key}").stdout
    assert "[PROJ-12](https://jira.example.com/browse/PROJ-12)" in md


@pytest.mark.parametrize("args", [["--issue-pattern", "("], ["--issue-url-template", "https://x/browse"],
                                  ["--from", "nope"], ["--to", "nope"]])
def test_usage_errors(tmp_path, args):
    assert call(S, "--path", make_repo(tmp_path), *args).returncode == 2


def test_not_a_repo_and_bad_path(tmp_path):
    assert call(S, "--path", tmp_path).returncode == 2
    assert call(S, "--path", tmp_path / "missing").returncode == 2


def test_git_missing_exit_3(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    r = call(S, "--path", repo)
    assert r.returncode == 3 and "git" in r.stderr


def test_fail_on_never_trips_on_info(tmp_path):
    assert call(S, "--path", make_repo(tmp_path), "--fail-on", "low").returncode == 0


def test_help_and_save(tmp_path):
    r = run_cli("ey-release-notes", "release_notes.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "exit codes:" in r.stdout
    repo = make_repo(tmp_path)
    out = tmp_path / "notes.md"
    assert call(S, "--path", repo, "--output", out, "--save", "--quiet").returncode == 0
    assert out.read_text().startswith("## Unreleased")
    assert len(list((repo / ".ey-agents/reports/ey-release-notes").glob("*.md"))) == 1


def test_golden_sample(tmp_path, monkeypatch, deterministic):
    golden = ROOT / "tests/skills/ey-release-notes/golden/sample.json"
    repo = make_repo(tmp_path)
    monkeypatch.chdir(repo)
    rep = report("--path", ".", "--version-label", "1.1.0", "--issue-url-template",
                 "https://jira.example.com/browse/{key}")
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
