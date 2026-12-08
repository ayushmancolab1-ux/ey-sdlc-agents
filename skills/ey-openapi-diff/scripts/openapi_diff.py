#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml>=6"]  # optional: without it only JSON specs are accepted
# ///
"""Lint an OpenAPI 3.x spec, or diff two versions and classify changes as breaking or non-breaking.

JSON is read natively; YAML needs PyYAML. Local $refs (#/components/...) are resolved, with a guard
against recursive schemas. Swagger 2.0 is handled on a best-effort basis.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-openapi-diff", "1.0.0"
EPILOG = """examples:
  python3 scripts/openapi_diff.py lint api/openapi.json --path .
  python3 scripts/openapi_diff.py lint api/openapi.yaml --path . --format json
  python3 scripts/openapi_diff.py diff api/v1.json api/v2.json --path . --format json
  python3 scripts/openapi_diff.py diff old.json new.json --fail-on breaking     # CI gate
  python3 scripts/openapi_diff.py diff old.json new.json --format sarif --output api.sarif

SPEC, OLD and NEW are resolved against the current directory, then against --path.
The common flags (--path, --format, --fail-on, ...) go after the subcommand.
--fail-on breaking is the same as --fail-on high (every breaking change is high severity).

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error (bad spec, YAML without PyYAML)
"""
HTTP_METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace")

LINT_RULES = {
    "EY-OAS-001": ("medium", "Operation has no operationId"),
    "EY-OAS-002": ("low", "Operation has no summary or description"),
    "EY-OAS-003": ("medium", "2xx response has no JSON schema"),
    "EY-OAS-004": ("medium", "No security schemes are defined"),
    "EY-OAS-005": ("low", "Path segment is not kebab-case"),
    "EY-OAS-006": ("high", "Duplicate operationId"),
    "EY-OAS-007": ("low", "Operation documents no 4xx response"),
    "EY-OAS-008": ("medium", "Local $ref cannot be resolved"),
}
DIFF_RULES = {
    "EY-OAS-101": ("high", "Path removed"),
    "EY-OAS-102": ("high", "Operation (method) removed"),
    "EY-OAS-103": ("high", "New required parameter"),
    "EY-OAS-104": ("high", "Parameter type changed"),
    "EY-OAS-105": ("high", "Response code removed"),
    "EY-OAS-106": ("high", "Response property removed"),
    "EY-OAS-107": ("high", "Property type changed"),
    "EY-OAS-108": ("high", "Request body field newly required"),
    "EY-OAS-109": ("high", "Enum value removed"),
    "EY-OAS-120": ("info", "Path added"),
    "EY-OAS-121": ("info", "Operation (method) added"),
    "EY-OAS-122": ("info", "Optional parameter added"),
}
SARIF_RULES = {k: v[1] for k, v in {**LINT_RULES, **DIFF_RULES}.items()}

# --------------------------------------------------------------------------- loading


def load_spec(arg: str, root: Path) -> tuple[dict, str, str]:
    """(document, display path, raw text). YAML needs PyYAML; anything else is a usage error."""
    p = Path(arg)
    if not p.is_absolute():
        p = next((c for c in (Path.cwd() / arg, root / arg) if c.is_file()), root / arg)
    if not p.is_file():
        raise ey.UsageError(f"spec not found: {arg}")
    text = ey.read_text(p)
    try:
        shown = ey.posix_rel(p, root)
    except ValueError:
        shown = Path(arg).as_posix()
    if p.suffix.lower() in (".yaml", ".yml") or not text.lstrip().startswith("{"):
        try:
            import yaml  # type: ignore[import-not-found]
        except ImportError as e:
            raise ey.UsageError(f"{shown} is YAML, which needs PyYAML (pip install pyyaml). "
                                "Install it or convert the spec to JSON and run again.") from e
        try:
            doc = yaml.safe_load(text)
        except yaml.YAMLError as e:
            raise ey.UsageError(f"{shown}: invalid YAML: {e}") from e
    else:
        try:
            doc = json.loads(text)
        except ValueError as e:
            raise ey.UsageError(f"{shown}: invalid JSON: {e}") from e
    if not isinstance(doc, dict) or not ("openapi" in doc or "swagger" in doc):
        raise ey.UsageError(f"{shown} is not an OpenAPI document (no 'openapi' or 'swagger' key)")
    return doc, shown, text


def _pointer(doc, ref: str):
    cur = doc
    for raw in ref[2:].split("/"):
        key = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        elif isinstance(cur, list) and key.isdigit() and int(key) < len(cur):
            cur = cur[int(key)]
        else:
            return None
    return cur


def resolve(node, doc, broken: set[str], stack: tuple[str, ...] = ()):
    """Inline local $refs. A ref already on the stack (recursive schema) is left as {'$ref': ...}."""
    # shortcut: shared schemas are re-inlined at every use, fine for typical specs; memoise if huge specs get slow
    if isinstance(node, list):
        return [resolve(x, doc, broken, stack) for x in node]
    if not isinstance(node, dict):
        return node
    ref = node.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/"):
        if ref in stack:
            return {"$ref": ref}
        target = _pointer(doc, ref)
        if target is None:
            broken.add(ref)
            return node
        return resolve(target, doc, broken, (*stack, ref))
    return {k: resolve(v, doc, broken, stack) for k, v in node.items()}


def operations(doc: dict) -> dict[tuple[str, str], dict]:
    out = {}
    for path, item in (doc.get("paths") or {}).items():
        if not isinstance(item, dict):
            continue
        shared = item.get("parameters") or []
        for m in HTTP_METHODS:
            op = item.get(m)
            if isinstance(op, dict):
                own = {(p.get("in"), p.get("name")) for p in op.get("parameters") or [] if isinstance(p, dict)}
                inherited = [p for p in shared if isinstance(p, dict) and (p.get("in"), p.get("name")) not in own]
                out[(path, m)] = {**op, "parameters": [*inherited, *(op.get("parameters") or [])],
                                  "responses": {str(k): v for k, v in (op.get("responses") or {}).items()}}
    return out


def line_of(text: str, needle: str) -> int | None:
    """Line of the first key equal to needle (JSON "needle": or YAML needle:)."""
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith((f'"{needle}"', f"'{needle}'", f"{needle}:")):
            return i
    return None


def _json_schema(holder: dict):
    """Schema of the JSON media type of a response/requestBody (or the Swagger 2 'schema')."""
    if not isinstance(holder, dict):
        return None
    content = holder.get("content") or {}
    for mt, media in content.items():
        if (mt.split(";")[0].strip() == "application/json" or mt.endswith("+json")) and isinstance(media, dict):
            return media.get("schema")
    if content:
        first = next(iter(content.values()))
        return first.get("schema") if isinstance(first, dict) else None
    return holder.get("schema")


def _is_json(holder: dict) -> bool:
    return any(mt.split(";")[0].strip() == "application/json" or mt.endswith("+json")
               for mt in (holder.get("content") or {}))


# --------------------------------------------------------------------------- lint


def lint(doc: dict, shown: str, text: str) -> tuple[list[dict], dict]:
    broken: set[str] = set()
    rdoc = resolve(doc, doc, broken)
    findings = []

    def add(rule, msg, line=None, key="", rec=""):
        sev, title = LINT_RULES[rule]
        findings.append(ey.finding(f"{rule}:{key or msg}", rule, sev, f"{title}: {msg}" if msg else title, shown,
                                   line, recommendation=rec))

    ops = operations(rdoc)
    seen_ids: dict[str, list[str]] = {}
    for (path, m), op in ops.items():
        label, ln = f"{m.upper()} {path}", line_of(text, path)
        oid = op.get("operationId")
        if not oid:
            add("EY-OAS-001", label, ln, label, "Add a unique camelCase operationId; code generators and SDKs need it.")
        else:
            seen_ids.setdefault(oid, []).append(label)
        if not (op.get("summary") or op.get("description")):
            add("EY-OAS-002", label, ln, label, "Add a one-line summary that says what the operation does.")
        responses = op.get("responses") or {}
        for code, resp in responses.items():
            if not code.startswith("2") or code == "204" or not isinstance(resp, dict):
                continue
            if _is_json(resp) and not _json_schema(resp):
                add("EY-OAS-003", f"{label} {code} declares JSON content without a schema", ln, f"{label} {code}",
                    "Describe the response body with a schema (ideally a $ref to components/schemas).")
            elif m == "get" and not resp.get("content") and not resp.get("schema"):
                add("EY-OAS-003", f"{label} {code} has no response body schema", ln, f"{label} {code}",
                    "Describe what the GET returns with a JSON schema.")
        if not any(c.startswith("4") for c in responses):
            add("EY-OAS-007", label, ln, label, "Document at least the 4xx errors clients must handle (400, 404, ...).")
    for oid, where in seen_ids.items():
        if len(where) > 1:
            add("EY-OAS-006", f"'{oid}' is used by {', '.join(where)}", line_of(text, "operationId"), oid,
                "Make every operationId unique.")
    schemes = (doc.get("components") or {}).get("securitySchemes") or doc.get("securityDefinitions")
    if not schemes:
        add("EY-OAS-004", "", line_of(text, "components"), "security",
            "Define securitySchemes (e.g. bearer/OAuth2) and apply them with a global 'security' requirement.")
    for path in doc.get("paths") or {}:
        bad = [s for s in path.strip("/").split("/") if s and not s.startswith("{")
               and not all(c.islower() or c.isdigit() or c in "-." for c in s)]
        if bad:
            add("EY-OAS-005", f"{path} ({', '.join(bad)})", line_of(text, path), path,
                "Use lowercase kebab-case path segments (e.g. /order-items), consistently across the API.")
    for ref in sorted(broken):
        ln = next((i for i, line in enumerate(text.splitlines(), 1) if ref in line), None)
        add("EY-OAS-008", ref, ln, ref, "Fix the reference or add the missing component.")
    summary = {"spec": shown, "paths": len(doc.get("paths") or {}), "operations": len(ops),
               "api_version": str((doc.get("info") or {}).get("version", "")),
               "openapi": str(doc.get("openapi") or doc.get("swagger"))}
    return findings, summary


# --------------------------------------------------------------------------- diff


def _type(schema) -> str | None:
    if not isinstance(schema, dict):
        return None
    t = schema.get("type")
    return ",".join(sorted(t)) if isinstance(t, list) else t


def compare_schema(old, new, where: str, direction: str, out: list, depth: int = 0) -> None:
    """Breaking changes between two resolved schemas. direction: 'request' or 'response'."""
    if not isinstance(old, dict) or not isinstance(new, dict) or depth > 25:
        return
    if _type(old) and _type(new) and _type(old) != _type(new):
        out.append(("EY-OAS-107", f"{where}: type {_type(old)} -> {_type(new)}"))
        return
    removed = [v for v in old.get("enum") or [] if v not in (new.get("enum") or [])]
    if removed and new.get("enum"):
        out.append(("EY-OAS-109", f"{where}: removed {', '.join(map(str, removed))}"))
    oprops, nprops = old.get("properties") or {}, new.get("properties") or {}
    if direction == "response":
        for name in sorted(set(oprops) - set(nprops)):
            out.append(("EY-OAS-106", f"{where}.{name}"))
    else:
        for name in sorted(set(new.get("required") or []) - set(old.get("required") or [])):
            out.append(("EY-OAS-108", f"{where}.{name}"))
    for name in sorted(set(oprops) & set(nprops)):
        compare_schema(oprops[name], nprops[name], f"{where}.{name}", direction, out, depth + 1)
    if "items" in old and "items" in new:
        compare_schema(old["items"], new["items"], f"{where}[]", direction, out, depth + 1)


def _param_schema(p: dict) -> dict:
    return p.get("schema") if isinstance(p.get("schema"), dict) else p  # Swagger 2 keeps type on the parameter


def compare_operation(old: dict, new: dict, out: list) -> None:
    oparams = {(p.get("in"), p.get("name")): p for p in old.get("parameters") or [] if isinstance(p, dict)}
    nparams = {(p.get("in"), p.get("name")): p for p in new.get("parameters") or [] if isinstance(p, dict)}
    for key, p in sorted(nparams.items(), key=lambda kv: str(kv[0])):
        label = f"{key[0]} parameter '{key[1]}'"
        if key not in oparams:
            out.append(("EY-OAS-103" if p.get("required") else "EY-OAS-122", label))
            continue
        if p.get("required") and not oparams[key].get("required"):
            out.append(("EY-OAS-103", f"{label} is now required"))
        os_, ns = _param_schema(oparams[key]), _param_schema(p)
        if _type(os_) and _type(ns) and _type(os_) != _type(ns):
            out.append(("EY-OAS-104", f"{label}: {_type(os_)} -> {_type(ns)}"))
        removed = [v for v in os_.get("enum") or [] if v not in (ns.get("enum") or [])]
        if removed and ns.get("enum"):
            out.append(("EY-OAS-109", f"{label}: removed {', '.join(map(str, removed))}"))
    orb, nrb = old.get("requestBody") or {}, new.get("requestBody") or {}
    if nrb.get("required") and not orb.get("required") and orb:
        out.append(("EY-OAS-108", "request body is now required"))
    compare_schema(_json_schema(orb), _json_schema(nrb), "request", "request", out)
    oresp, nresp = old.get("responses") or {}, new.get("responses") or {}
    for code in sorted(set(oresp) - set(nresp)):
        out.append(("EY-OAS-105", code))
    for code in sorted(set(oresp) & set(nresp)):
        compare_schema(_json_schema(oresp[code]), _json_schema(nresp[code]), f"response {code}", "response", out)


def diff(old: dict, new: dict, old_shown: str, new_shown: str, old_text: str, new_text: str):
    ob, nb = set(), set()
    oops, nops = operations(resolve(old, old, ob)), operations(resolve(new, new, nb))
    opaths, npaths = set(old.get("paths") or {}), set(new.get("paths") or {})
    changes = []  # (rule, path, method, detail)
    for path in sorted(opaths - npaths):
        changes.append(("EY-OAS-101", path, None, ""))
    for path in sorted(npaths - opaths):
        changes.append(("EY-OAS-120", path, None, ""))
    for path, m in sorted(set(oops) - set(nops)):
        if path in npaths:
            changes.append(("EY-OAS-102", path, m, ""))
    for path, m in sorted(set(nops) - set(oops)):
        if path in opaths:
            changes.append(("EY-OAS-121", path, m, ""))
    for key in sorted(set(oops) & set(nops)):
        found: list = []
        compare_operation(oops[key], nops[key], found)
        changes += [(rule, key[0], key[1], detail) for rule, detail in found]
    findings = []
    for rule, path, m, detail in changes:
        sev, title = DIFF_RULES[rule]
        removed = rule in ("EY-OAS-101", "EY-OAS-102")
        op = f"{m.upper()} {path}" if m else path
        kind = "breaking" if sev == "high" else "non-breaking"
        findings.append(ey.finding(
            f"{rule}:{op}:{detail}", rule, sev, f"{title}: {op}" + (f" ({detail})" if detail else ""),
            old_shown if removed else new_shown, line_of(old_text if removed else new_text, path),
            recommendation=("Restore it, or version the API (new major version / path) and tell consumers."
                            if kind == "breaking" else "No action needed; mention it in the changelog."),
            change=kind, operation=op))
    by_kind = Counter(f["change"] for f in findings)
    summary = {"old": old_shown, "new": new_shown,
               "old_version": str((old.get("info") or {}).get("version", "")),
               "new_version": str((new.get("info") or {}).get("version", "")),
               "breaking": by_kind.get("breaking", 0), "non_breaking": by_kind.get("non-breaking", 0)}
    artifacts = {"removed_operations": [f"{m.upper()} {p}" for p, m in sorted(set(oops) - set(nops))],
                 "added_operations": [f"{m.upper()} {p}" for p, m in sorted(set(nops) - set(oops))],
                 "unresolved_refs": sorted(ob | nb)}
    return findings, summary, artifacts


# --------------------------------------------------------------------------- CLI


def build_parser() -> argparse.ArgumentParser:
    common = ey.build_parser(TOOL, VERSION, __doc__, EPILOG)
    fail_on = next(a for a in common._actions if a.dest == "fail_on")
    fail_on.choices = [*ey.FAIL_ON, "breaking"]
    fail_on.help = "exit 1 when a finding is at or above this severity; 'breaking' = high (default: none)"
    ap = argparse.ArgumentParser(prog=TOOL, description=__doc__, epilog=EPILOG,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"{TOOL} {VERSION}")
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="{lint,diff}")
    kw = {"parents": [common], "add_help": False, "epilog": EPILOG,
          "formatter_class": argparse.RawDescriptionHelpFormatter}
    lint_p = sub.add_parser("lint", help="lint one spec for quality issues", description="Lint one OpenAPI spec.", **kw)
    lint_p.add_argument("spec", metavar="SPEC", help="OpenAPI file (.json, or .yaml/.yml with PyYAML)")
    diff_p = sub.add_parser("diff", help="classify changes between two specs as breaking or non-breaking",
                            description="Diff two OpenAPI specs.", **kw)
    diff_p.add_argument("old", metavar="OLD", help="the previous spec")
    diff_p.add_argument("new", metavar="NEW", help="the new spec")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.fail_on == "breaking":
        args.fail_on = "high"

    def go() -> int:
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        if args.cmd == "lint":
            doc, shown, text = load_spec(args.spec, root)
            findings, summary = lint(doc, shown, text)
            artifacts: dict = {}
            title = f"OpenAPI lint: {shown}"
        else:
            old, old_shown, old_text = load_spec(args.old, root)
            new, new_shown, new_text = load_spec(args.new, root)
            findings, summary, artifacts = diff(old, new, old_shown, new_shown, old_text, new_text)
            title = f"OpenAPI diff: {old_shown} -> {new_shown}"
        by_sev = Counter(f["severity"] for f in findings)
        summary = {"mode": args.cmd, **summary, "findings": len(findings),
                   "by_severity": {s: by_sev.get(s, 0) for s in reversed(ey.SEVERITIES)}}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts)
        counts = ", ".join(f"{k} {v}" for k, v in summary["by_severity"].items() if v) or "none"
        if args.cmd == "lint":
            lines = [f"{summary['operations']} operations on {summary['paths']} paths "
                     f"(OpenAPI {summary['openapi']}, API version {summary['api_version'] or 'unset'})",
                     f"Findings: {len(findings)} ({counts})"]
        else:
            lines = [f"API version {summary['old_version'] or '?'} -> {summary['new_version'] or '?'}",
                     f"Breaking changes: {summary['breaking']}; non-breaking: {summary['non_breaking']}",
                     "Breaking changes need a new major version or a coordinated consumer migration"]
        md = ey.render_md(report, title, lines)
        return ey.emit(args, report, md, SARIF_RULES, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
