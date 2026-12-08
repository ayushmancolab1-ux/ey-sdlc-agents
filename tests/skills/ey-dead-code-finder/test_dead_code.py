"""ey-dead-code-finder: Python ast index and JS/TS import graph, one positive and one negative per rule.

Python fixtures are written at runtime (they contain deliberately unused imports that the repo linter would flag).
"""
import json
import re
import shutil

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import SAMPLES, call, load_script, run_cli

S = load_script("ey-dead-code-finder", "dead_code.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
HERE = ROOT / "tests/skills/ey-dead-code-finder"

PY_PROJECT = {
    "pyproject.toml": '[project.scripts]\ntool = "pkg.entry:run_cli"\n',
    "pkg/__init__.py": "from .core import used_fn\nimport os\n",
    "pkg/core.py": (
        '"""Core module: recursive_only is mentioned in this docstring but that does not count."""\n'
        "import json\n"
        "import sys  # noqa: F401\n"
        "from typing import TYPE_CHECKING\n"
        "from collections import OrderedDict\n"
        "try:\n"
        "    import yaml\n"
        "except ImportError:\n"
        "    pass\n"
        "if TYPE_CHECKING:\n"
        "    pass\n"
        "__all__ = ['public_api']\n"
        "\n"
        "def used_fn():\n"
        "    return _helper()\n"
        "\n"
        "def _helper():\n"
        "    return 1\n"
        "\n"
        "def recursive_only(n):\n"
        "    return recursive_only(n - 1) if n else 0\n"
        "\n"
        "def public_api():\n"
        "    return 2\n"
        "\n"
        "def by_string():\n"
        "    return 3\n"
        "\n"
        "def register(f):\n"
        "    return f\n"
        "\n"
        "@register\n"
        "def decorated():\n"
        "    return 4\n"
        "\n"
        "class UnusedClass:\n"
        "    pass\n"
        "\n"
        "class UsedClass:\n"
        "    pass\n"
        "\n"
        "def annotated(x: 'OrderedDict') -> None:\n"
        "    return None\n"
    ),
    "pkg/cli.py": ("from pkg import core\n\n\ndef main():\n"
                   "    print(core.UsedClass(), getattr(core, 'by_string'), core.annotated(1))\n\n\n"
                   "if __name__ == '__main__':\n    main()\n"),
    "pkg/entry.py": "def run_cli():\n    return 0\n",
    "pkg/orphan.py": "def lonely():\n    return 0\n",
    "pkg/sub/__init__.py": "from . import rel\n",
    "pkg/sub/rel.py": "from ..core import UsedClass\n\n\ndef rel_fn():\n    return UsedClass()\n",
    "pkg/bad.py": "def broken(:\n",
    "script_tool.py": "print('run me by hand')\n",
    "run.py": "#!/usr/bin/env python3\nprint('entry')\n",
    "tests/test_core.py": ("import pytest\nfrom pkg.core import used_fn\n\n\n@pytest.fixture\ndef thing():\n"
                           "    return 1\n\n\ndef test_used(thing):\n    assert used_fn() == thing\n"),
}


def _write(root, files):
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
    return root


def _json(*args):
    r = call(S, *args, "--format", "json", "--quiet")
    return r, json.loads(r.stdout)


def _index(rep):
    return {(f["rule"], f["file"], f["symbol"]): f["confidence"] for f in rep["findings"]}


@pytest.fixture
def py_report(tmp_path):
    _, rep = _json("--path", _write(tmp_path, PY_PROJECT))
    return rep


@pytest.fixture
def js_report(tmp_path):
    repo = tmp_path / "js"
    shutil.copytree(HERE / "fixtures/js-app", repo)
    _, rep = _json("--path", repo)
    return rep


# ---------------------------------------------------------------- Python
@pytest.mark.parametrize("key,conf", [
    (("EY-DC-001", "pkg/core.py", "recursive_only"), "high"),
    (("EY-DC-001", "pkg/core.py", "public_api"), "low"),
    (("EY-DC-001", "pkg/core.py", "by_string"), "medium"),
    (("EY-DC-001", "pkg/core.py", "decorated"), "low"),
    (("EY-DC-001", "pkg/sub/rel.py", "rel_fn"), "high"),
    (("EY-DC-002", "pkg/core.py", "UnusedClass"), "high"),
    (("EY-DC-004", "pkg/orphan.py", "pkg/orphan.py"), "high"),
    (("EY-DC-004", "script_tool.py", "script_tool.py"), "medium"),
    (("EY-DC-005", "pkg/core.py", "json"), "high"),
    (("EY-DC-005", "pkg/core.py", "OrderedDict"), "medium"),
    (("EY-DC-005", "pkg/core.py", "yaml"), "low"),
    (("EY-DC-005", "pkg/__init__.py", "os"), "low"),
    (("EY-DC-005", "pkg/__init__.py", "used_fn"), "low"),
])
def test_python_positive(py_report, key, conf):
    assert _index(py_report).get(key) == conf


@pytest.mark.parametrize("symbol", ["used_fn", "_helper", "register", "UsedClass", "annotated", "main", "run_cli",
                                    "thing", "test_used", "sys", "TYPE_CHECKING", "lonely", "core", "pytest"])
def test_python_negative_symbols(py_report, symbol):
    # pkg/__init__.py re-exports used_fn: that is a separate low-confidence import candidate
    assert symbol not in {f["symbol"] for f in py_report["findings"] if f["file"] != "pkg/__init__.py"}


def test_python_entry_files_never_orphans(py_report):
    orphans = {f["file"] for f in py_report["findings"] if f["rule"] == "EY-DC-004"}
    assert orphans == {"pkg/orphan.py", "script_tool.py"}
    assert py_report["artifacts"]["parse_errors"] == ["pkg/bad.py"]
    assert py_report["summary"]["python_files"] == len([k for k in PY_PROJECT if k.endswith(".py")])


# ---------------------------------------------------------------- JavaScript / TypeScript
@pytest.mark.parametrize("key,conf", [
    (("EY-DC-001", "src/format.ts", "neverCalled"), "high"),
    (("EY-DC-003", "lib/util.js", "unusedCjs"), "high"),
    (("EY-DC-003", "src/format.ts", "doubled"), "high"),
    (("EY-DC-003", "src/format.ts", "LOCAL_ONLY"), "medium"),
    (("EY-DC-003", "pages/index.tsx", "helperForPage"), "low"),
    (("EY-DC-004", "src/legacy/Old.tsx", "src/legacy/Old.tsx"), "high"),
    (("EY-DC-004", "src/routes.ts", "src/routes.ts"), "medium"),
    (("EY-DC-004", "src/components/index.ts", "src/components/index.ts"), "high"),
    (("EY-DC-005", "src/components/Card.tsx", "useMemo"), "high"),
    (("EY-DC-005", "src/components/Card.tsx", "React"), "low"),
])
def test_js_positive(js_report, key, conf):
    assert _index(js_report).get(key) == conf


@pytest.mark.parametrize("symbol", ["shout", "formatName", "fmt", "used", "run", "x", "y", "lazyValue", "Props",
                                    "getStaticProps", "default", "names", "Card", "About", "Old"])
def test_js_negative_symbols(js_report, symbol):
    assert symbol not in {f["symbol"] for f in js_report["findings"]}


def test_js_entry_points_and_frameworks(js_report):
    entries = {e["file"]: e["kind"] for e in js_report["artifacts"]["entry_points"]}
    assert entries == {"lib/index.js": "package.json", "tools/gen.mjs": "package.json",
                       "pages/index.tsx": "framework", "app/about/page.tsx": "framework",
                       "src/format.test.ts": "test"}
    assert js_report["summary"]["frameworks"] == ["nextjs"]


def test_ts_react_sample(tmp_path):
    repo = tmp_path / "ts-react"
    shutil.copytree(SAMPLES / "ts-react", repo)
    _, rep = _json("--path", repo)
    assert _index(rep) == {("EY-DC-004", "src/components/Orphan.tsx", "src/components/Orphan.tsx"): "high",
                           ("EY-DC-003", "src/utils/format.ts", "formatPercent"): "high",
                           ("EY-DC-003", "src/utils/format.ts", "UNUSED_CONSTANT"): "high"}


def test_angular_conventions_low_confidence(tmp_path):
    _write(tmp_path, {
        "angular.json": "{}",
        "src/main.ts": "import { AppModule } from './app/app.module';\nboot(AppModule);\n",
        "src/app/app.module.ts": "export class AppModule {}\nexport const EXTRA = 1;\n",
        "src/app/app.routes.ts": "export const routes = [];\n",
        "src/environments/environment.prod.ts": "export const environment = {};\n",
    })
    _, rep = _json("--path", tmp_path)
    assert rep["summary"]["frameworks"] == ["angular"]
    idx = _index(rep)
    assert idx[("EY-DC-003", "src/app/app.module.ts", "EXTRA")] == "low"
    assert ("EY-DC-004", "src/app/app.routes.ts", "src/app/app.routes.ts") not in idx
    assert idx[("EY-DC-004", "src/environments/environment.prod.ts", "src/environments/environment.prod.ts")]


def test_parse_js_forms():
    p = S.parse_js("import D, * as ns from './a';\nimport { a as b, type T } from './b';\nimport './side';\n"
                   "const { x, y: z } = require('./c');\nconst w = require('./d').prop;\nconst all = require('./e');\n"
                   "export * as grp from './f';\nmodule.exports = run;\nexports.named = 1;\n"
                   "export { local as pub };\nconst url = 'http://x//y'; // trailing comment\n")
    imps = {i["spec"]: (i["names"], i["whole"]) for i in p["imports"]}
    assert imps["./a"] == ([("default", "D"), ("*", "ns")], True)
    assert imps["./b"] == ([("a", "b"), ("T", "T")], False)
    assert imps["./side"] == ([], False)
    assert imps["./c"] == ([("x", "x"), ("y", "z")], False)
    assert imps["./d"] == ([("prop", "prop")], False)
    assert imps["./e"] == ([], True) and imps["./f"] == ([], True)
    assert {n for n, _ in p["exports"]} == {"grp", "default", "named", "pub"}
    assert "http://x//y" in p["code"] and "trailing comment" not in p["code"]


def test_strip_js_comments_keeps_strings_and_lines():
    src = "a = '//not' /* multi\nline */ + `t//`; // c\nb"
    out = S.strip_js_comments(src)
    assert out.count("\n") == src.count("\n") and "'//not'" in out and "`t//`" in out and "multi" not in out


def test_resolve_relative_alias_js_to_ts_and_index():
    files = {"src/format.ts", "src/components/index.ts", "lib/x.js"}
    assert S.resolve("../format", "src/components/Card.tsx", files) == "src/format.ts"
    assert S.resolve("./format.js", "src/a.ts", files) == "src/format.ts"
    assert S.resolve("@/components", "pages/a.tsx", files) == "src/components/index.ts"
    assert S.resolve("react", "src/a.ts", files) is None
    assert S.resolve("lib/x", "src/a.ts", files) == "lib/x.js"


def test_bad_package_json_and_exports_shapes(tmp_path):
    _write(tmp_path, {"package.json": "{not json", "a/package.json": '{"exports": {".": ["./main.js"]}}',
                      "b/package.json": "[1]", "a/main.js": "export const k = 1;\n", "lone.js": "x;\n"})
    _, rep = _json("--path", tmp_path)
    files = {f["file"] for f in rep["findings"]}
    assert files == {"lone.js"}


# ---------------------------------------------------------------- CLI and formats
def test_min_confidence_filter(tmp_path):
    _write(tmp_path, PY_PROJECT)
    _, rep = _json("--path", tmp_path, "--min-confidence", "high")
    assert rep["findings"] and {f["confidence"] for f in rep["findings"]} == {"high"}


def test_exit_codes_schema_and_severity(tmp_path):
    _write(tmp_path, PY_PROJECT)
    r = run_cli("ey-dead-code-finder", "dead_code.py", "--path", tmp_path, "--format", "json", "--fail-on", "low")
    assert r.returncode == 1, r.stderr
    rep = json.loads(r.stdout)
    jsonschema.validate(rep, SCHEMA)
    assert all(f["severity"] == ("info" if f["confidence"] == "low" else "low") for f in rep["findings"])
    assert all("\\" not in f["file"] for f in rep["findings"])
    assert call(S, "--path", tmp_path, "--fail-on", "medium").returncode == 0
    assert call(S, "--path", tmp_path / "missing").returncode == 2
    (tmp_path / ".ey-agents").mkdir()
    (tmp_path / ".ey-agents/profile.yaml").write_text("x: [unclosed\n")
    assert call(S, "--path", tmp_path).returncode == 2


def test_empty_repo(tmp_path):
    _, rep = _json("--path", tmp_path)
    assert rep["findings"] == [] and rep["summary"]["files_scanned"] == 0
    assert "No findings." in call(S, "--path", tmp_path).stdout


def test_markdown_and_sarif(tmp_path):
    shutil.copytree(SAMPLES / "ts-react", tmp_path / "r")
    md = call(S, "--path", tmp_path / "r", "--quiet").stdout
    assert md.startswith("# Dead code candidates")
    assert "| Confidence | Rule | Location | Message | Reason |" in md and "`src/utils/format.ts:5`" in md
    out = tmp_path / "d.sarif"
    assert call(S, "--path", tmp_path / "r", "--format", "sarif", "--output", out).returncode == 0
    sarif = json.loads(out.read_text())
    assert {r["ruleId"] for r in sarif["runs"][0]["results"]} == {"EY-DC-003", "EY-DC-004"}


def test_rules_reference_matches_script():
    ref = (ROOT / "toolkits/code-quality/ey-dead-code-finder/references/detection-rules.md").read_text()
    assert set(re.findall(r"^\| (EY-DC-\d{3}) \|", ref, re.M)) == set(S.RULES)


def test_skill_md_guardrail():
    text = (ROOT / "toolkits/code-quality/ey-dead-code-finder/SKILL.md").read_text()
    assert "Present the candidates. Delete only what the user confirms, then run the tests." in text


def test_help_and_in_process_main(tmp_path, capsys):
    r = run_cli("ey-dead-code-finder", "dead_code.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "exit codes:" in r.stdout
    assert S.main(["--path", str(tmp_path), "--format", "json", "--quiet"]) == 0
    assert json.loads(capsys.readouterr().out)["tool"] == "ey-dead-code-finder"


def test_golden_sample(tmp_path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    repo = tmp_path / "ts-react"
    shutil.copytree(SAMPLES / "ts-react", repo)
    monkeypatch.chdir(repo)
    rep = json.loads(call(S, "--path", ".", "--format", "json", "--quiet").stdout)
    golden = HERE / "golden/sample.json"
    if not golden.exists():  # first run writes it; review before committing
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
