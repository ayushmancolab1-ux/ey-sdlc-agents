"""ey-openapi-diff: one positive and one negative case per lint and diff rule, $ref resolution, YAML, CLI."""
import copy
import json
import re
import sys
from pathlib import Path

import jsonschema
import pytest

from tests.conftest import ROOT
from tests.skills.conftest import SAMPLES, call, load_script, run_cli

S = load_script("ey-openapi-diff", "openapi_diff.py")
SCHEMA = json.loads((ROOT / "shared/python/report.schema.json").read_text())
FIX = Path(__file__).parent / "fixtures"
API = SAMPLES / "java-spring" / "api"
V1, V2 = API / "openapi-v1.json", API / "openapi-v2.json"


def base() -> dict:
    """A spec with no lint findings."""
    return {
        "openapi": "3.0.3", "info": {"title": "Items", "version": "1.0.0"},
        "paths": {"/stock-items/{id}": {
            "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
            "get": {"operationId": "getItem", "summary": "Get an item",
                    "parameters": [{"name": "view", "in": "query", "schema": {"type": "string",
                                                                              "enum": ["full", "short"]}}],
                    "responses": {"200": {"description": "OK", "content": {"application/json": {
                        "schema": {"$ref": "#/components/schemas/Item"}}}},
                        "404": {"description": "Not found"}}},
            "put": {"operationId": "putItem", "description": "Replace an item",
                    "requestBody": {"content": {"application/json": {"schema": {
                        "$ref": "#/components/schemas/Item"}}}},
                    "responses": {"204": {"description": "Done"}, "400": {"description": "Bad"}}}}},
        "components": {
            "schemas": {"Item": {"type": "object", "required": ["id"], "properties": {
                "id": {"type": "string"}, "kind": {"type": "string", "enum": ["a", "b"]},
                "tags": {"type": "array", "items": {"type": "object", "properties": {"k": {"type": "string"}}}}}}},
            "securitySchemes": {"bearer": {"type": "http", "scheme": "bearer"}}},
    }


def lint_rules(doc) -> list[str]:
    return sorted(f["rule"] for f in S.lint(doc, "s.json", json.dumps(doc, indent=2))[0])


def diff_rules(old, new) -> list[str]:
    return sorted(f["rule"] for f in S.diff(old, new, "o.json", "n.json", "", "")[0])


def op(doc, m="get"):
    return doc["paths"]["/stock-items/{id}"][m]


def item(doc):
    return doc["components"]["schemas"]["Item"]


# ---------------------------------------------------------------- lint rules

def test_clean_spec_has_no_lint_findings():
    assert lint_rules(base()) == []


LINT_POSITIVE = {
    "EY-OAS-001": lambda d: op(d).pop("operationId"),
    "EY-OAS-002": lambda d: op(d).pop("summary"),
    "EY-OAS-003": lambda d: op(d)["responses"]["200"]["content"]["application/json"].pop("schema"),
    "EY-OAS-004": lambda d: d["components"].pop("securitySchemes"),
    "EY-OAS-005": lambda d: d["paths"].update({"/stockItems": d["paths"].pop("/stock-items/{id}")}),
    "EY-OAS-006": lambda d: op(d, "put").update(operationId="getItem"),
    "EY-OAS-007": lambda d: op(d)["responses"].pop("404"),
    "EY-OAS-008": lambda d: item(d)["properties"].update(owner={"$ref": "#/components/schemas/Nope"}),
}


@pytest.mark.parametrize("rule", sorted(LINT_POSITIVE))
def test_lint_rule_positive(rule):
    doc = base()
    LINT_POSITIVE[rule](doc)
    assert rule in lint_rules(doc)


LINT_NEGATIVE = {  # near-misses that must not fire
    "EY-OAS-001": lambda d: op(d).update(operationId="x"),
    "EY-OAS-002": lambda d: (op(d).pop("summary"), op(d).update(description="Gets it")),
    "EY-OAS-003": lambda d: op(d)["responses"].update({"200": {"description": "csv",
                                                               "content": {"text/csv": {}}}}),
    "EY-OAS-004": lambda d: (d["components"].pop("securitySchemes"),
                             d.update(swagger="2.0", securityDefinitions={"k": {"type": "apiKey"}})),
    "EY-OAS-005": lambda d: d["paths"].update({"/v1/stock-items/{itemId}/x.json": {}}),
    "EY-OAS-006": lambda d: op(d, "put").update(operationId="replaceItem"),
    "EY-OAS-007": lambda d: op(d)["responses"].update({"4XX": {"description": "x"}}),
    "EY-OAS-008": lambda d: item(d)["properties"].update(owner={"$ref": "other.json#/Owner"}),
}


@pytest.mark.parametrize("rule", sorted(LINT_NEGATIVE))
def test_lint_rule_negative(rule):
    doc = base()
    LINT_NEGATIVE[rule](doc)
    assert rule not in lint_rules(doc)


def test_get_without_body_and_json_without_schema():
    doc = base()
    op(doc)["responses"]["200"] = {"description": "OK"}
    op(doc, "put")["responses"]["201"] = {"description": "Created"}  # non-GET without body is fine
    fs = S.lint(doc, "s.json", "")[0]
    assert [f["message"] for f in fs] == ["2xx response has no JSON schema: GET /stock-items/{id} 200 has no "
                                          "response body schema"]


def test_rules_reference_matches_script():
    ref = (ROOT / "toolkits/architecture-api/ey-openapi-diff/references/lint-and-diff-rules.md").read_text()
    assert set(re.findall(r"\| (EY-OAS-\d{3}) \|", ref)) == set(S.LINT_RULES) | set(S.DIFF_RULES)


# ---------------------------------------------------------------- $ref resolution

def test_resolve_local_refs_recursion_and_pointer_escapes():
    doc = {"components": {"schemas": {"Node": {"type": "object", "properties": {
        "child": {"$ref": "#/components/schemas/Node"}}}, "a/b": {"type": "integer"}}},
        "x": [{"$ref": "#/components/schemas/a~1b"}, {"$ref": "#/x/9"}, {"$ref": "#/x/0/$ref"}]}
    broken = set()
    out = S.resolve({"$ref": "#/components/schemas/Node"}, doc, broken)
    assert out["properties"]["child"] == {"$ref": "#/components/schemas/Node"}  # inlined once, then guarded
    assert S.resolve(doc["x"], doc, broken)[0] == {"type": "integer"}
    assert broken == {"#/x/9"}
    assert S.resolve({"$ref": "https://x/y.json"}, doc, broken) == {"$ref": "https://x/y.json"}


def test_yaml_fixture_lint_with_recursive_schema(deterministic):
    r = call(S, "lint", FIX / "inventory.yaml", "--path", FIX, "--format", "json")
    assert r.returncode == 0, r.stderr
    rep = json.loads(r.stdout)
    jsonschema.validate(rep, SCHEMA)
    got = sorted((f["rule"], f["line"]) for f in rep["findings"])
    assert got == [("EY-OAS-001", 27), ("EY-OAS-002", 6), ("EY-OAS-003", 16), ("EY-OAS-004", 40),
                   ("EY-OAS-005", 6), ("EY-OAS-005", 16), ("EY-OAS-006", 8), ("EY-OAS-007", 6),
                   ("EY-OAS-008", 34)]
    assert rep["findings"][0]["file"] == "inventory.yaml"
    assert rep["summary"]["openapi"] == "3.0.3" and rep["summary"]["operations"] == 3


def test_yaml_without_pyyaml_exits_2(monkeypatch):
    monkeypatch.setitem(sys.modules, "yaml", None)
    r = call(S, "lint", FIX / "inventory.yaml")
    assert r.returncode == 2 and "PyYAML" in r.stderr and "JSON" in r.stderr


# ---------------------------------------------------------------- diff rules

def test_identical_specs_no_changes():
    assert diff_rules(base(), base()) == []


DIFF_POSITIVE = {
    "EY-OAS-101": lambda d: d["paths"].pop("/stock-items/{id}"),
    "EY-OAS-102": lambda d: d["paths"]["/stock-items/{id}"].pop("put"),
    "EY-OAS-103": lambda d: op(d)["parameters"].append({"name": "region", "in": "header", "required": True}),
    "EY-OAS-104": lambda d: op(d)["parameters"][0]["schema"].update(type="integer"),
    "EY-OAS-105": lambda d: op(d)["responses"].pop("404"),
    "EY-OAS-106": lambda d: item(d)["properties"].pop("kind"),
    "EY-OAS-107": lambda d: item(d)["properties"]["tags"]["items"]["properties"]["k"].update(type="number"),
    "EY-OAS-108": lambda d: item(d)["required"].append("kind"),
    "EY-OAS-109": lambda d: item(d)["properties"]["kind"].update(enum=["a"]),
    "EY-OAS-120": lambda d: d["paths"].update({"/health": {"get": {}}}),
    "EY-OAS-121": lambda d: d["paths"]["/stock-items/{id}"].update(delete={"responses": {}}),
    "EY-OAS-122": lambda d: op(d)["parameters"].append({"name": "page", "in": "query"}),
}


@pytest.mark.parametrize("rule", sorted(DIFF_POSITIVE))
def test_diff_rule_positive(rule):
    new = base()
    DIFF_POSITIVE[rule](new)
    assert rule in diff_rules(base(), new)


DIFF_NEGATIVE = {  # near-misses: changes that look similar but are not this rule
    "EY-OAS-101": lambda o, n: n["paths"]["/stock-items/{id}"].pop("put"),
    "EY-OAS-102": lambda o, n: n["paths"].pop("/stock-items/{id}"),
    "EY-OAS-103": lambda o, n: op(n)["parameters"].append({"name": "page", "in": "query", "required": False}),
    "EY-OAS-104": lambda o, n: op(n)["parameters"][0]["schema"].update(format="uuid"),
    "EY-OAS-105": lambda o, n: op(n)["responses"].update({"500": {"description": "x"}}),
    "EY-OAS-106": lambda o, n: item(n)["properties"].update(extra={"type": "string"}),
    "EY-OAS-107": lambda o, n: item(o)["properties"]["id"].pop("type"),
    "EY-OAS-108": lambda o, n: item(n)["required"].clear(),
    "EY-OAS-109": lambda o, n: item(n)["properties"]["kind"].pop("enum"),
    "EY-OAS-120": lambda o, n: n["paths"]["/stock-items/{id}"].update(delete={"responses": {}}),
    "EY-OAS-121": lambda o, n: n["paths"].update({"/health": {"get": {}}}),
    "EY-OAS-122": lambda o, n: op(n)["parameters"].append({"name": "page", "in": "query", "required": True}),
}


@pytest.mark.parametrize("rule", sorted(DIFF_NEGATIVE))
def test_diff_rule_negative(rule):
    old, new = base(), base()
    DIFF_NEGATIVE[rule](old, new)
    assert rule not in diff_rules(old, new)


def test_param_becomes_required_and_param_enum_and_body_required():
    new = base()
    op(new)["parameters"][0]["required"] = True
    op(new)["parameters"][0]["schema"]["enum"] = ["full"]
    op(new, "put")["requestBody"]["required"] = True
    assert diff_rules(base(), new) == ["EY-OAS-103", "EY-OAS-108", "EY-OAS-109"]


def test_swagger2_parameter_types():
    old = {"swagger": "2.0", "paths": {"/a": {"get": {"parameters": [{"name": "n", "in": "query",
                                                                      "type": "string"}]}}}}
    new = copy.deepcopy(old)
    new["paths"]["/a"]["get"]["parameters"][0]["type"] = "integer"
    assert diff_rules(old, new) == ["EY-OAS-104"]


def test_fixture_diff_v1_v2(deterministic):
    r = call(S, "diff", V1, V2, "--path", API, "--format", "json", "--fail-on", "breaking")
    assert r.returncode == 1, r.stderr
    rep = json.loads(r.stdout)
    jsonschema.validate(rep, SCHEMA)
    got = sorted((f["rule"], f["change"], f["operation"]) for f in rep["findings"])
    assert got == [("EY-OAS-101", "breaking", "/orders"),
                   ("EY-OAS-103", "breaking", "GET /orders/{id}"),
                   ("EY-OAS-105", "breaking", "GET /orders/{id}"),
                   ("EY-OAS-106", "breaking", "GET /orders/{id}"),
                   ("EY-OAS-107", "breaking", "GET /orders/{id}"),
                   ("EY-OAS-120", "non-breaking", "/customers")]
    assert rep["summary"]["breaking"] == 5 and rep["summary"]["non_breaking"] == 1
    assert rep["artifacts"]["removed_operations"] == ["POST /orders"]
    assert rep["artifacts"]["added_operations"] == ["GET /customers"]
    removed = next(f for f in rep["findings"] if f["rule"] == "EY-OAS-101")
    assert removed["file"] == "openapi-v1.json" and removed["line"] == 16


def test_fixture_lint_v2():
    rep = json.loads(call(S, "lint", V2, "--format", "json").stdout)
    assert sorted(f["rule"] for f in rep["findings"]) == ["EY-OAS-001", "EY-OAS-002", "EY-OAS-003",
                                                          "EY-OAS-007", "EY-OAS-007"]


# ---------------------------------------------------------------- CLI, outputs and exit codes

def test_exit_codes_and_fail_on():
    assert call(S, "diff", V1, V2).returncode == 0
    assert call(S, "diff", V1, V2, "--fail-on", "high").returncode == 1
    assert call(S, "diff", V1, V1, "--fail-on", "breaking").returncode == 0
    assert call(S, "lint", V1, "--fail-on", "low").returncode == 1
    assert call(S, "lint", V1, "--fail-on", "medium").returncode == 0


@pytest.mark.parametrize("content", ["{bad json", '{"info": {}}', "[1, 2]", "a: [unclosed"])
def test_bad_specs_exit_2(tmp_path, content):
    p = tmp_path / ("s.json" if content.startswith(("{", "[")) else "s.yaml")
    p.write_text(content)
    r = call(S, "lint", p)
    assert r.returncode == 2 and r.stderr.startswith("error:")


def test_usage_errors(tmp_path):
    assert call(S, "lint", tmp_path / "missing.json").returncode == 2
    assert call(S, "lint", V1, "--path", tmp_path / "nope").returncode == 2
    assert call(S).returncode == 2
    assert call(S, "diff", V1).returncode == 2
    assert call(S, "lint", V1, "--fail-on", "worst").returncode == 2


def test_spec_resolved_against_path_and_outside_root(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rep = json.loads(call(S, "lint", "openapi-v1.json", "--path", API, "--format", "json").stdout)
    assert rep["summary"]["spec"] == rep["findings"][0]["file"] == "openapi-v1.json"
    rep = json.loads(call(S, "lint", V1, "--path", tmp_path, "--format", "json").stdout)
    assert rep["findings"][0]["file"] == V1.as_posix()  # outside --path: shown as given, POSIX-style


def test_windows_style_relative_spec(tmp_path, monkeypatch):
    (tmp_path / "api").mkdir()
    (tmp_path / "api" / "v1.json").write_text(V1.read_text())
    monkeypatch.chdir(tmp_path)
    rep = json.loads(call(S, "lint", str(Path("api") / "v1.json"), "--format", "json").stdout)
    assert rep["findings"][0]["file"] == "api/v1.json"


def test_markdown_and_sarif(tmp_path):
    md = call(S, "diff", V1, V2).stdout
    assert md.startswith("# OpenAPI diff:") and "Breaking changes: 5; non-breaking: 1" in md
    assert "| high | EY-OAS-101 |" in md
    md = call(S, "lint", V1).stdout
    assert md.startswith("# OpenAPI lint:") and "2 operations on 2 paths" in md
    out = tmp_path / "api.sarif"
    assert call(S, "diff", V1, V2, "--format", "sarif", "--output", out).returncode == 0
    sarif = json.loads(out.read_text())
    assert sarif["version"] == "2.1.0" and len(sarif["runs"][0]["results"]) == 6


def test_save_writes_report(tmp_path, deterministic):
    (tmp_path / "v1.json").write_text(V1.read_text())
    assert call(S, "lint", "v1.json", "--path", tmp_path, "--save", "--quiet").returncode == 0
    assert (tmp_path / ".ey-agents/reports/ey-openapi-diff/20231114-2213.md").is_file()


def test_help():
    r = run_cli("ey-openapi-diff", "openapi_diff.py", "--help")
    assert r.returncode == 0 and "examples:" in r.stdout and "exit codes" in r.stdout and "lint" in r.stdout
    r = run_cli("ey-openapi-diff", "openapi_diff.py", "diff", "--help")
    assert r.returncode == 0 and "--fail-on" in r.stdout and "breaking" in r.stdout and "--path" in r.stdout
    r = run_cli("ey-openapi-diff", "openapi_diff.py", "--version")
    assert r.returncode == 0 and "1.0.0" in r.stdout


def test_golden_sample(monkeypatch, deterministic):
    golden = ROOT / "tests/skills/ey-openapi-diff/golden/sample.json"
    monkeypatch.chdir(API)
    rep = json.loads(call(S, "diff", "openapi-v1.json", "openapi-v2.json", "--path", ".", "--format", "json").stdout)
    if not golden.exists():  # first run writes it; review before committing
        golden.parent.mkdir(exist_ok=True)
        golden.write_text(json.dumps(rep, indent=2) + "\n")
    assert rep == json.loads(golden.read_text())
