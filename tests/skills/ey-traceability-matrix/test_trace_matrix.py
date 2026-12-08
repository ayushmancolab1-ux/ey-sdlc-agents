"""ey-traceability-matrix: the three sample repos copied into one temp git repo plus a small requirements folder."""
import json
import re
import shutil
import subprocess

import pytest

from tests.conftest import ROOT
from tests.skills.conftest import SAMPLES, call, git_commit, git_init, load_script, run_cli

S = load_script("ey-traceability-matrix", "trace_matrix.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
FIX = ROOT / "tests/skills/ey-traceability-matrix/fixtures"
RX = S.id_regex(r"[A-Z]+-\d+")
JAVA = "java-spring/src/main/java/com/example/orders/OrderService.java"
APEX = "salesforce-dx/force-app/main/default/classes/AccountService.cls"


@pytest.fixture(autouse=True)
def fixed_dates(monkeypatch):
    for k in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(k, "2024-03-01T12:00:00Z")


def make_tree(path):
    for name in ("java-spring", "ts-react", "salesforce-dx"):
        shutil.copytree(SAMPLES / name, path / name)
    shutil.copytree(FIX / "requirements", path / "docs/sdlc/requirements")
    (path / "ts-react/src/utils/orphan.spec.ts").write_text("// STORY-404 placeholder\nit('x', () => {});\n")
    return path


def make_repo(path):
    make_tree(path)
    git_init(path)
    git_commit(path, "chore: import samples")
    (path / JAVA).write_text((path / JAVA).read_text() + "\n// guard tuned\n")
    git_commit(path, "feat(orders): tune credit guard\n\nImplements STORY-1")
    subprocess.run(["git", "tag", "v1"], cwd=path, check=True)
    (path / APEX).write_text((path / APEX).read_text() + "\n// tiers\n")
    git_commit(path, "feat(crm): STORY-21 tier accounts")
    return path


def report(*args):
    r = call(S, *args, "--format", "json")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# --- units: positive and negative per convention -----------------------------------------------------
@pytest.mark.parametrize("rel", ["src/test/java/a/FooTest.java", "tests/unit/helpers.py", "a/test_x.py", "a/x_test.py",
                                 "src/a.test.ts", "src/a.spec.ts", "classes/AccountServiceTest.cls", "a/__tests__/b.js",
                                 "src/a.test.tsx"])
def test_is_test_file_positive(rel):
    assert S.is_test_file(rel)


@pytest.mark.parametrize("rel", ["src/main/java/Foo.java", "src/Button.tsx", "contest/x.py", "docs/testing.md",
                                 "classes/AccountService.cls", "src/latest.ts"])
def test_is_test_file_negative(rel):
    assert not S.is_test_file(rel)


def test_stories_from_markdown():
    text = (FIX / "requirements/orders.md").read_text() + (FIX / "requirements/storefront.md").read_text()
    got = [(s["id"], s["title"]) for s in S.stories_from_markdown(text, "r.md", RX)]
    # not EPIC-01 (table/field) nor STORY-100 (mid-sentence)
    assert got == [("STORY-1", "Credit-limit guard for order approval"),
                   ("STORY-2", "Expose order decisions over HTTP"), ("STORY-7", "Accessible primary button"),
                   ("STORY-21", "Tier accounts by revenue"), ("STORY-99", "Export orders to CSV")]


def test_stories_from_csv_columns():
    got = S.stories_from_csv((FIX / "jira-export.csv").read_text(encoding="utf-8-sig"), "j.csv")
    assert [(s["id"], s["title"], s["line"]) for s in got] == [("STORY-7", "Accessible primary button", 2),
                                                              ("STORY-50", "Audit log", 3)]
    assert S.stories_from_csv("Key,Other\nAB-1,x\n", "k.csv") == [
        {"id": "AB-1", "title": "", "file": "k.csv", "line": 2}]
    with pytest.raises(S.ey.UsageError):
        S.stories_from_csv("Summary\nx\n", "bad.csv")


def test_test_refs_comments_and_annotations():
    src = '@Tag("STORY-1")\n// STORY-2 and STORY-12\n# STORY-3\n * STORY-4\n@pytest.mark.story("STORY-5")\n'
    assert S.test_refs(src, RX) == {"STORY-1": 1, "STORY-2": 2, "STORY-12": 2, "STORY-3": 3, "STORY-4": 4,
                                   "STORY-5": 5}
    assert S.test_refs('String s = "STORY-6"; assertEquals(STORY_7, x);\n', RX) == {}


def test_bad_id_pattern():
    with pytest.raises(S.ey.UsageError):
        S.id_regex("(")


# --- end to end -------------------------------------------------------------------------------------------
def test_full_matrix(tmp_path):
    rep = report("--path", make_repo(tmp_path))
    import jsonschema
    jsonschema.validate(rep, SCHEMA)
    s = rep["summary"]
    assert (s["stories_total"], s["with_tests"], s["without_tests"], s["without_commits"]) == (5, 3, 2, 3)
    assert s["commits_scanned"] == 3 and s["git"] is True and s["unknown_test_refs"] == 1
    rows = {r["id"]: r for r in rep["artifacts"]["matrix"]}
    assert rows["STORY-1"]["tests"] == ["java-spring/src/test/java/com/example/orders/OrderServiceTest.java"]
    assert rows["STORY-1"]["files"] == [JAVA] and len(rows["STORY-1"]["commits"][0]) == 12
    assert rows["STORY-7"]["tests"] == ["ts-react/src/utils/format.test.ts"]
    assert rows["STORY-21"]["files"] == [APEX] and rows["STORY-21"]["status"] == "tested"
    assert rows["STORY-2"]["tests"] == [] and rows["STORY-2"]["source"] == "docs/sdlc/requirements/orders.md:13"
    rules = sorted((f["rule"], f["story"]) for f in rep["findings"])
    assert rules == [("EY-RTM-001", "STORY-2"), ("EY-RTM-001", "STORY-99"), ("EY-RTM-002", "STORY-404"),
                     ("EY-RTM-003", "STORY-2"), ("EY-RTM-003", "STORY-7"), ("EY-RTM-003", "STORY-99")]
    unknown = next(f for f in rep["findings"] if f["rule"] == "EY-RTM-002")
    assert (unknown["file"], unknown["line"], unknown["severity"]) == ("ts-react/src/utils/orphan.spec.ts", 1, "low")
    assert "\\" not in json.dumps(rep["artifacts"])  # POSIX paths only


def test_since_tag(tmp_path):
    repo = make_repo(tmp_path)
    rows = {r["id"]: r for r in report("--path", repo, "--since", "v1")["artifacts"]["matrix"]}
    assert rows["STORY-1"]["commits"] == [] and len(rows["STORY-21"]["commits"]) == 1
    assert call(S, "--path", repo, "--since", "nope").returncode == 2


def test_csv_stories_merge(tmp_path):
    repo = make_repo(tmp_path)
    shutil.copy(FIX / "jira-export.csv", repo / "jira.csv")
    rep = report("--path", repo, "--stories-csv", "jira.csv")
    ids = [r["id"] for r in rep["artifacts"]["matrix"]]
    assert ids[-1] == "STORY-50" and ids.count("STORY-7") == 1 and rep["summary"]["stories_total"] == 6


def test_csv_only_without_requirements_dir(tmp_path):
    shutil.copy(FIX / "jira-export.csv", tmp_path / "jira.csv")
    rep = report("--path", tmp_path, "--stories-csv", "jira.csv")
    assert rep["summary"]["stories_total"] == 2 and rep["summary"]["git"] is False


def test_without_git_repo_skips_commits(tmp_path):
    rep = report("--path", make_tree(tmp_path))
    assert rep["summary"]["git"] is False and rep["summary"]["without_commits"] is None
    assert "EY-RTM-003" not in {f["rule"] for f in rep["findings"]}
    assert "commits not linked" in call(S, "--path", tmp_path).stdout
    assert call(S, "--path", tmp_path, "--since", "v1").returncode == 2


def test_profile_id_pattern(tmp_path):
    repo = make_tree(tmp_path)
    (repo / ".ey-agents").mkdir()
    (repo / ".ey-agents/profile.yaml").write_text('integrations: { issue_key_pattern: "STORY-[12]" }\n')
    assert [r["id"] for r in report("--path", repo)["artifacts"]["matrix"]] == ["STORY-1", "STORY-2"]


@pytest.mark.parametrize("args", [["--stories", "nope"], ["--stories-csv", "nope.csv"], ["--id-pattern", "("],
                                  ["--id-pattern", "ZZZ-\\d+"]])
def test_usage_errors(tmp_path, args):
    assert call(S, "--path", make_tree(tmp_path), *args).returncode == 2


def test_no_stories_and_bad_path(tmp_path):
    r = call(S, "--path", tmp_path)
    assert r.returncode == 2 and "no story IDs" in r.stderr
    assert call(S, "--path", tmp_path / "missing").returncode == 2


def test_git_missing_exit_3(tmp_path, monkeypatch):
    repo = make_tree(tmp_path)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert call(S, "--path", repo).returncode == 3


def test_fail_on(tmp_path):
    repo = make_tree(tmp_path)
    assert call(S, "--path", repo, "--fail-on", "medium").returncode == 1
    assert call(S, "--path", repo, "--fail-on", "high").returncode == 0


def test_markdown_csv_and_save(tmp_path):
    repo = make_repo(tmp_path / "r")
    out = tmp_path / "out/rtm.csv"
    r = call(S, "--path", repo, "--csv", out, "--save", "--quiet")
    assert r.returncode == 0
    md = r.stdout
    assert md.startswith("# Traceability matrix\n") and "- Stories: 5 total, 3 with tests, 2 without tests" in md
    assert "## Matrix" in md and re.search(r"\| STORY-99 \| Export orders to CSV \| untested \| — \|", md)
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "story_id,title,source,status,tests,commits,files" and len(lines) == 6
    saved = repo / ".ey-agents/reports/ey-traceability-matrix"
    assert (saved / "traceability.csv").read_text(encoding="utf-8") == out.read_text(encoding="utf-8")
    assert (saved / "traceability.md").read_text(encoding="utf-8") == md
    assert len(list(saved.glob("*-*.md"))) == 1  # the timestamped report from --save


def test_matrix_md_truncates_and_empty():
    rows = [{"id": "A-1", "title": "a|b", "status": "tested", "tests": [f"t{i}" for i in range(7)], "commits": [],
             "files": []}]
    md = S.matrix_md(rows)
    assert "a\\|b" in md and "+2 more" in md
    assert "No stories found" in S.matrix_md([])


def test_help():
    r = run_cli("ey-traceability-matrix", "trace_matrix.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "exit codes:" in r.stdout and "--stories-csv" in r.stdout


def test_golden_sample(tmp_path, monkeypatch, deterministic):
    golden = ROOT / "tests/skills/ey-traceability-matrix/golden/sample.json"
    repo = make_repo(tmp_path)
    monkeypatch.chdir(repo)
    rep = report("--path", ".")
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
