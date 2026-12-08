"""ey-code-health-scan: complexity per language, duplication, thresholds, churn, output formats and golden."""
import json
import re
import shutil
import types

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import call, git_commit, git_init, load_script, run_cli

S = load_script("ey-code-health-scan", "code_health.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
HERE = ROOT / "tests/skills/ey-code-health-scan"
MIXED = HERE / "fixtures/mixed"


def _copy(tmp_path):
    dest = tmp_path / "repo"
    shutil.copytree(MIXED, dest)
    return dest


def _json(*args):
    r = call(S, *args, "--format", "json", "--quiet")
    return r, json.loads(r.stdout)


def _profile(repo, body):
    (repo / ".ey-agents").mkdir(exist_ok=True)
    (repo / ".ey-agents/profile.yaml").write_text(body)


# ---------------------------------------------------------------- complexity
def test_python_cc_counts_every_decision_kind():
    src = ("def f(a, b):\n"
           "    if a and b or a:\n"          # if + 2 boolean operands
           "        return [x for x in a if x]\n"  # comprehension for + if
           "    while b:\n"
           "        b -= 1\n"
           "    try:\n"
           "        pass\n"
           "    except ValueError:\n"
           "        pass\n"
           "    assert a\n"
           "    match a:\n"
           "        case 1:\n"
           "            return 1 if b else 2\n"  # case + ternary
           "    def inner():\n"
           "        if a:\n"
           "            return 1\n"
           "    return inner\n")
    fs = {f["name"]: f for f in S.python_functions(src)}
    assert fs["f"]["cc"] == 1 + 3 + 2 + 1 + 1 + 1 + 1 + 1
    assert fs["inner"]["cc"] == 2  # nested function measured on its own
    assert fs["f"]["line"] == 1 and fs["f"]["end_line"] == 17


def test_python_simple_and_syntax_error():
    assert S.python_functions("def g():\n    return 1\n")[0]["cc"] == 1
    assert S.python_functions("def broken(:\n") == []


@pytest.mark.parametrize("lang,src,expected", [
    ("java", "class A { int f(int a) { if (a > 0 && a < 9) { return 1; } return a > 2 ? 1 : 0; } }", {"f": 4}),
    ("csharp", "class A { int P { get { return 1; } } void Run(int[] xs) { foreach (var x in xs) "
               "{ if (x > 0 || x < 1) {} } } }", {"Run": 4}),
    ("go", "package m\nfunc (s *S) Get(id int) (int, error) {\n\tif id > 0 {\n\t\treturn 1, nil\n\t}\n"
           "\treturn 0, nil\n}\n", {"Get": 2}),
    ("typescript", "export const h = async (e: E) => {\n  const v = a?.b ?? c;\n  if (v) { return 1; }\n};\n",
     {"h": 2}),
    ("javascript", "function g(a) {\n  switch (a) { case 1: break; case 2: break; }\n"
                   "  try { } catch (e) { }\n  while (a) { }\n}\n", {"g": 5}),
    ("apex", "trigger T on Account (before insert) {\n for (Account a : Trigger.new) { }\n}", {"T": 2}),
])
def test_brace_cc_positive(lang, src, expected):
    got = {f["name"]: f["cc"] for f in S.brace_functions(src, lang)}
    assert got == expected


def test_brace_cc_negative_comments_strings_controls_and_anonymous_classes():
    src = ('class A {\n  // if (x) { && || }\n  /* for (;;) { } */\n  void f() {\n    String s = "if (a) && b";\n'
           '    Runnable r = new Runnable() { };\n    if (x) { }\n  }\n}\n')
    fs = S.brace_functions(src, "java")
    assert [(f["name"], f["cc"], f["line"]) for f in fs] == [("f", 2, 4)]
    assert S.brace_functions("x = f(a)\ntry {\n} finally {\n}\n", "javascript") == []
    assert S.brace_functions("if (a) {\n}\n", "javascript") == []


def test_nested_lambda_measured_separately():
    fs = S.brace_functions("function outer() {\n  xs.forEach(function (i) { if (i) {} });\n  if (a) {}\n}\n",
                           "javascript")
    assert sorted((f["name"], f["cc"]) for f in fs) == [("(anonymous)", 2), ("outer", 2)]


def test_lizard_used_when_installed(tmp_path, monkeypatch):
    fake_fn = types.SimpleNamespace(name="viaLizard", start_line=1, end_line=3, cyclomatic_complexity=7)
    fake = types.SimpleNamespace(analyze_file=types.SimpleNamespace(
        analyze_source_code=lambda rel, text: types.SimpleNamespace(function_list=[fake_fn])))
    monkeypatch.setattr(S, "lizard", fake)
    (tmp_path / "a.ts").write_text("x\n")
    (tmp_path / "b.cls").write_text("public class B { void m() { if (a) {} } }\n")
    _, rep = _json("--path", tmp_path)
    assert rep["summary"]["engine"] == "lizard"
    names = {f["name"] for f in rep["artifacts"]["functions"]}
    assert names == {"viaLizard", "m"}  # Apex stays on the built-in counter


# ---------------------------------------------------------------- rules
def test_rule_cc_high_and_medium_positive(tmp_path):
    _, rep = _json("--path", _copy(tmp_path))
    cc = {f["symbol"]: f["severity"] for f in rep["findings"] if f["rule"] == "EY-CH-001"}
    assert cc == {"price": "high", "tier": "medium"}


def test_rule_cc_negative(tmp_path):
    (tmp_path / "a.py").write_text("def ok(a):\n    return a\n")
    _, rep = _json("--path", tmp_path)
    assert rep["findings"] == []


def test_rule_long_function_and_large_file(tmp_path):
    repo = _copy(tmp_path)
    _profile(repo, "code_health:\n  function_lines: 20\n  file_lines: 30\n")
    _, rep = _json("--path", repo)
    longf = {f["symbol"] for f in rep["findings"] if f["rule"] == "EY-CH-002"}
    big = {f["file"] for f in rep["findings"] if f["rule"] == "EY-CH-003"}
    assert longf == {"price", "tier"}
    assert big == {"app/calc.py", "src/Billing.java"}
    _, default = _json("--path", _copy(tmp_path / "x"))
    assert not {f["rule"] for f in default["findings"]} & {"EY-CH-002", "EY-CH-003"}


def test_rule_duplication_positive_with_masked_literals(tmp_path):
    _, rep = _json("--path", _copy(tmp_path))
    dups = [f for f in rep["findings"] if f["rule"] == "EY-CH-004"]
    assert len(dups) == 1
    occ = dups[0]["occurrences"]
    assert [(o["file"], o["line"]) for o in occ] == [("src/Billing.java", 31), ("src/Ledger.java", 5)]
    assert rep["summary"]["clone_groups"] == 1 and rep["summary"]["duplication_pct"] > 0


def test_rule_duplication_negative(tmp_path):
    repo = _copy(tmp_path)
    _, rep = _json("--path", repo, "--min-dup-lines", "8")  # the shared block is 7 lines
    assert not [f for f in rep["findings"] if f["rule"] == "EY-CH-004"]
    (tmp_path / "y").mkdir()
    body = "\n".join(f"v{i} = call_{i}(x)" for i in range(8))
    (tmp_path / "y/a.py").write_text(body)
    (tmp_path / "y/b.py").write_text(body.replace("call_", "other_"))  # identifiers are not masked
    _, rep = _json("--path", tmp_path / "y")
    assert rep["summary"]["clone_groups"] == 0 and rep["summary"]["duplication_pct"] == 0


def test_clone_groups_merge_and_ignore_self_overlap():
    norm = {"a": [(i + 1, f"l{i}") for i in range(10)], "b": [(i + 1, f"l{i}") for i in range(10)],
            "c": [(i + 1, "same") for i in range(4)]}
    groups, dup = S.find_clones(norm, 3)
    assert groups == [{"lines": 10, "occurrences": [{"file": "a", "line": 1, "end_line": 10},
                                                     {"file": "b", "line": 1, "end_line": 10}]}]
    assert dup == 20


def test_norm_lines_masks_literals_and_drops_punctuation():
    a = S.norm_lines('x = "one"  # note\n}\ny = 42\n', "python")
    b = S.norm_lines("x = 'two'\n}\ny   =   7\n", "python")
    assert a == b == [(1, 'x=S'), (3, "y=0")]


# ---------------------------------------------------------------- thresholds and usage
def test_profile_thresholds_and_flag_precedence(tmp_path):
    repo = _copy(tmp_path)
    _profile(repo, "code_health:\n  cc_warn: 25\n  cc_high: 30\n  min_dup_lines: 9\n")
    _, rep = _json("--path", repo, "--min-dup-lines", "7")
    t = rep["summary"]["thresholds"]
    assert t["cc_warn"] == 25 and t["min_dup_lines"] == 7
    assert not [f for f in rep["findings"] if f["rule"] == "EY-CH-001"]


@pytest.mark.parametrize("profile", ["code_health: 5\n", "code_health:\n  cc_warn: high\n",
                                     "code_health:\n  file_lines: 0\n", "code_health: [unclosed\n"])
def test_bad_profile_is_usage_error(tmp_path, profile):
    _profile(tmp_path, profile)
    assert call(S, "--path", tmp_path).returncode == 2


def test_usage_errors(tmp_path):
    assert call(S, "--path", tmp_path / "nope").returncode == 2
    assert call(S, "--path", tmp_path, "--min-dup-lines", "1").returncode == 2
    assert call(S, "--path", tmp_path, "--top", "-1").returncode == 2
    assert call(S, "--path", tmp_path, "--format", "xml").returncode == 2


def test_thresholds_reference_matches_script():
    ref = (ROOT / "toolkits/code-quality/ey-code-health-scan/references/thresholds.md").read_text()
    table = dict(re.findall(r"^\| (\w+) \| (\d+) \|", ref, re.M))
    assert {k: int(v) for k, v in table.items()} == S.DEFAULTS
    assert set(re.findall(r"\| (EY-CH-\d{3}) \|", ref)) == set(S.SARIF_RULES)


# ---------------------------------------------------------------- churn and hotspots
def test_churn_from_git_ranks_hotspots(tmp_path):
    repo = _copy(tmp_path)
    git_init(repo)
    git_commit(repo, "one")
    for i in range(3):
        with (repo / "src/Ledger.java").open("a") as fh:
            fh.write(f"// change {i}\n")
        git_commit(repo, f"touch {i}")
    _, rep = _json("--path", repo, "--top", "3")
    s = rep["summary"]
    assert s["churn_source"] == "git" and len(s["hotspots"]) == 3
    led = next(f for f in rep["artifacts"]["functions"] if f["name"] == "sumOdd")
    assert led["churn"] == 4 and led["score"] == led["cc"] * led["length"] * 4
    assert [h["score"] for h in s["hotspots"]] == sorted((h["score"] for h in s["hotspots"]), reverse=True)


def test_churn_without_git_or_commits(tmp_path):
    repo = _copy(tmp_path)
    _, rep = _json("--path", repo)
    assert rep["summary"]["churn_source"] == "none"
    assert all(f["churn"] == 1 for f in rep["artifacts"]["functions"])
    git_init(repo)  # a repository with no commits: git log fails, churn falls back to 1
    _, rep = _json("--path", repo)
    assert rep["summary"]["churn_source"] == "none"


def test_churn_relative_to_subdirectory(tmp_path):
    git_init(tmp_path)
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub/a.py").write_text("def f():\n    return 1\n")
    git_commit(tmp_path, "c")
    assert S.churn(tmp_path / "sub") == {"a.py": 1}


# ---------------------------------------------------------------- CLI and formats
def test_json_schema_exit_codes_and_posix_paths(tmp_path):
    repo = _copy(tmp_path)
    r = run_cli("ey-code-health-scan", "code_health.py", "--path", repo, "--format", "json", "--fail-on", "high")
    assert r.returncode == 1, r.stderr
    rep = json.loads(r.stdout)
    jsonschema.validate(rep, SCHEMA)
    assert all("\\" not in f["file"] for f in rep["findings"])
    assert {r["file"] for r in rep["artifacts"]["files"]} >= {"src/Billing.java", "force-app/AccountTrigger.trigger"}
    s = rep["summary"]
    assert (s["files"], s["functions"], s["max_cc"]) == (7, 11, 21)
    assert call(S, "--path", repo, "--fail-on", "critical").returncode == 0


def test_include_exclude_globs(tmp_path):
    repo = _copy(tmp_path)
    _, rep = _json("--path", repo, "--include", "src/**")
    assert {r["file"] for r in rep["artifacts"]["files"]} == {"src/Billing.java", "src/Ledger.java"}
    _, rep = _json("--path", repo, "--exclude", "src/**", "--exclude", "app/**")
    assert rep["summary"]["files"] == 4


def test_markdown_hotspots_and_sarif(tmp_path):
    repo = _copy(tmp_path)
    md = call(S, "--path", repo, "--quiet").stdout
    assert md.startswith("# Code health scan") and "## Hotspots" in md and "| price | `app/calc.py:4` |" in md
    out = tmp_path / "h.sarif"
    assert call(S, "--path", repo, "--format", "sarif", "--output", out).returncode == 0
    sarif = json.loads(out.read_text())
    assert {r["ruleId"] for r in sarif["runs"][0]["results"]} == {"EY-CH-001", "EY-CH-004"}
    empty = tmp_path / "empty"
    empty.mkdir()
    md = call(S, "--path", empty).stdout
    assert "No functions found" in md and "## Hotspots" not in md


def test_save_writes_report(tmp_path, deterministic):
    repo = _copy(tmp_path)
    call(S, "--path", repo, "--save", "--format", "json", "--quiet")
    assert (repo / ".ey-agents/reports/ey-code-health-scan/20231114-2213.json").is_file()


def test_unreadable_and_oversized_files_are_skipped(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("def f():\n    return 1\n")
    (tmp_path / "b.py").write_text("x = 1\n")
    monkeypatch.setattr(S, "MAX_BYTES", 10)
    rows, funcs, _ = S.analyse(tmp_path, ["a.py", "b.py", "gone.py"], S.DEFAULTS)
    assert [r["file"] for r in rows] == ["b.py"] and funcs == []


def test_help_and_in_process_main(tmp_path, capsys):
    r = run_cli("ey-code-health-scan", "code_health.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "exit codes:" in r.stdout
    assert S.main(["--path", str(_copy(tmp_path)), "--format", "json", "--quiet"]) == 0
    assert json.loads(capsys.readouterr().out)["tool"] == "ey-code-health-scan"


def test_golden_sample(tmp_path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    monkeypatch.setattr(S, "lizard", None)
    monkeypatch.chdir(_copy(tmp_path))
    rep = json.loads(call(S, "--path", ".", "--format", "json", "--quiet").stdout)
    golden = HERE / "golden/sample.json"
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
