#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Scan Salesforce Apex classes, triggers and LWC JavaScript for security and governor-limit risks.

Uses Salesforce Code Analyzer (`sf code-analyzer run`) when it is installed, otherwise the built-in
EY-APEX rules (comment/string-aware pattern and brace matching; no org or compiler needed).
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path, PureWindowsPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-apex-static-scan", "1.0.0"
EPILOG = """examples:
  python3 scripts/apex_scan.py --path .                          # markdown summary
  python3 scripts/apex_scan.py --path . --format json            # full findings
  python3 scripts/apex_scan.py --path . --engine builtin --format json
  python3 scripts/apex_scan.py --path . --format sarif --output apex.sarif
  python3 scripts/apex_scan.py --path . --fail-on high --include "force-app/**"

engines:
  auto           Salesforce Code Analyzer if `sf code-analyzer --help` works, else builtin (default)
  code-analyzer  require Salesforce Code Analyzer (exit 3 if sf or the plugin is missing)
  builtin        EY-APEX-001..010 rules only (see references/apex-rules.md)

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error, 3 sf/code-analyzer missing (--engine code-analyzer)
"""

# (id, title, severity, confidence); mirrored in references/apex-rules.md (a test checks they match)
RULES = [
    ("EY-APEX-001", "SOQL query inside a loop", "high", "high"),
    ("EY-APEX-002", "DML statement inside a loop", "high", "high"),
    ("EY-APEX-003", "Hardcoded Salesforce record ID", "medium", "medium"),
    ("EY-APEX-004", "Class without a sharing declaration", "medium", "high"),
    ("EY-APEX-005", "Possible SOQL injection in dynamic query", "high", "medium"),
    ("EY-APEX-006", "SOQL without CRUD/FLS enforcement", "low", "low"),
    ("EY-APEX-007", "Test class without assertions", "medium", "high"),
    ("EY-APEX-008", "Test uses SeeAllData=true", "medium", "high"),
    ("EY-APEX-009", "Unsafe DOM manipulation in LWC", "high", "medium"),
    ("EY-APEX-010", "eval or Function constructor in LWC", "high", "high"),
]
RULE = {r[0]: r for r in RULES}
SARIF_RULES = {r[0]: r[1] for r in RULES}
RECOMMEND = {
    "EY-APEX-001": "Move the query before the loop and query in bulk (WHERE Id IN :ids), then use a Map.",
    "EY-APEX-002": "Collect records in a List inside the loop and run one DML statement after it.",
    "EY-APEX-003": "Query the record by a stable key, or use Custom Metadata / Custom Settings; IDs differ per org.",
    "EY-APEX-004": ("Declare 'with sharing' (or 'inherited sharing'); use 'without sharing' only with a "
                    "documented reason."),
    "EY-APEX-005": "Use bind variables (Database.queryWithBinds or :var) or String.escapeSingleQuotes on user input.",
    "EY-APEX-006": "Add WITH USER_MODE (or AccessLevel.USER_MODE), or Security.stripInaccessible on the results.",
    "EY-APEX-007": "Assert the expected outcome with Assert.areEqual / System.assertEquals in every test method.",
    "EY-APEX-008": "Create test data in the test (@TestSetup or a factory) instead of SeeAllData=true.",
    "EY-APEX-009": "Render through the template (data binding) or lightning-formatted-rich-text instead of raw HTML.",
    "EY-APEX-010": "Remove dynamic code evaluation; Lightning Locker/LWS blocks it and it enables injection.",
}
SFCA_SEVERITY = {1: "critical", 2: "high", 3: "medium", 4: "low", 5: "info"}

LOOP_RE = re.compile(r"\b(for|while)\s*\(|\bdo\s*\{", re.I)
SOQL_RE = re.compile(r"\[\s*(?:select|find)\b", re.I)
DYN_RE = re.compile(r"\b(?:Database\.(?:query|queryWithBinds|countQuery|getQueryLocator)|Search\.query)\s*\(", re.I)
INJECT_RE = re.compile(r"\b(?:Database\.(?:query|countQuery|getQueryLocator)|Search\.query)\s*\(", re.I)
DML_RE = re.compile(r"(?<![\w.])(?:insert|update|upsert|delete|undelete|merge)\s+(?=[\w(\[])"
                    r"|\bDatabase\.(?:insert|update|upsert|delete|undelete|merge)\w*\s*\(", re.I)
ID_LITERAL_RE = re.compile(r"'([A-Za-z0-9]{15}(?:[A-Za-z0-9]{3})?)'")
ID_SHAPE_RE = re.compile(r"^[A-Za-z0-9]{5}000[A-Za-z0-9]+$")  # 3-char key prefix, 2-char pod, then zero padding
CLASS_RE = re.compile(r"\b(class|interface|enum)\s+(\w+)", re.I)
ISTEST_RE = re.compile(r"@istest\b", re.I)
TESTMETHOD_RE = re.compile(r"@istest\b|\btestmethod\b", re.I)
ASSERT_RE = re.compile(r"\b(?:System\.assert\w*|Assert\.\w+)\s*\(", re.I)
SEEALL_RE = re.compile(r"@istest\s*\([^)]*\bseealldata\s*=\s*true\b", re.I)
SECURE_SOQL_RE = re.compile(r"\bwith\s+(?:user_mode|security_enforced)\b|\buser_mode\b", re.I)
DOM_RE = re.compile(r"\.(?:innerHTML|outerHTML)\s*(?:\+?=)(?!=)|\.insertAdjacentHTML\s*\("
                    r"|\bdocument\.write(?:ln)?\s*\(")
EVAL_RE = re.compile(r"(?<![\w.$])eval\s*\(|\bnew\s+Function\s*\(")


def strip(text: str, quotes: str = "'\"`") -> tuple[str, str]:
    """(code, blank): comments become spaces in both; string contents also in `blank`. Offsets are kept."""
    code, blank = list(text), list(text)
    i, n = 0, len(text)
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
        elif text[i] in quotes:
            q, j = text[i], i + 1
            while j < n and text[j] != q and not (q != "`" and text[j] == "\n"):
                j += 2 if text[j] == "\\" else 1
            for k in range(i + 1, min(j, n)):
                if text[k] != "\n":
                    blank[k] = " "
            i = j + 1
            continue
        else:
            i += 1
            continue
        for k in range(i, j):
            if text[k] != "\n":
                code[k] = blank[k] = " "
        i = j
    return "".join(code), "".join(blank)


def close_of(s: str, i: int) -> int:
    """Index just past the bracket that closes the one at s[i]."""
    open_, close = s[i], {"(": ")", "{": "}", "[": "]"}[s[i]]
    depth = 0
    for j in range(i, len(s)):
        if s[j] == open_:
            depth += 1
        elif s[j] == close:
            depth -= 1
            if depth == 0:
                return j + 1
    return len(s)


def loop_bodies(blank: str) -> list[tuple[int, int]]:
    """(start, end) offsets of loop bodies; loop headers (e.g. SOQL for-loops) are not part of the body."""
    spans = []
    for m in LOOP_RE.finditer(blank):
        k = close_of(blank, m.end() - 1) if m.group(1) else m.end() - 1
        while k < len(blank) and blank[k].isspace():
            k += 1
        if k < len(blank) and blank[k] == "{":
            spans.append((k, close_of(blank, k)))
        else:
            end = blank.find(";", k)
            spans.append((k, len(blank) if end < 0 else end + 1))
    return spans


def line_of(text: str, off: int) -> int:
    return text.count("\n", 0, off) + 1


def is_test_class(blank: str) -> bool:
    m = CLASS_RE.search(blank)
    return bool(m and ISTEST_RE.search(re.split(r"[;{}]", blank[: m.start()])[-1]))


def _f(rid: str, rel: str, line: int, detail: str = "") -> dict:
    _, title, sev, conf = RULE[rid]
    return ey.finding(f"{rid}:{rel}:{line}", rid, sev, title + (f": {detail}" if detail else ""), rel, line,
                      recommendation=RECOMMEND[rid], confidence=conf)


def _injectable(m: re.Match, code: str, blank: str) -> bool:
    """True when the dynamic query argument is built by concatenation without escapeSingleQuotes."""
    end = close_of(blank, m.end() - 1)
    parts = [(blank[m.end():end - 1], code[m.end():end - 1])]
    ident = re.match(r"\s*(\w+)\s*(?:,|$)", parts[0][0])
    if ident:  # Database.query(q): look at how q was built earlier in the file
        for a in re.finditer(rf"\b{re.escape(ident.group(1))}\s*(\+?=)(?!=)", blank[: m.start()]):
            stop = blank.find(";", a.end())
            rhs = (blank[a.end():stop], code[a.end():stop])
            parts.append(("+ " + rhs[0], rhs[1]) if a.group(1) == "+=" else rhs)
    concatenated = any("+" in b for b, _ in parts)
    escaped = any("escapesinglequotes" in c.lower() for _, c in parts)
    return concatenated and not escaped


def scan_apex(text: str, rel: str) -> list[dict]:
    code, blank = strip(text, "'")
    out, is_cls = [], rel.lower().endswith(".cls")
    test = is_cls and is_test_class(blank)
    spans = loop_bodies(blank)
    in_loop = lambda off: any(s <= off < e for s, e in spans)  # noqa: E731
    for m in list(SOQL_RE.finditer(blank)) + list(DYN_RE.finditer(blank)):
        if in_loop(m.start()):
            out.append(_f("EY-APEX-001", rel, line_of(blank, m.start())))
    for m in DML_RE.finditer(blank):
        if in_loop(m.start()):
            out.append(_f("EY-APEX-002", rel, line_of(blank, m.start()), m.group(0).strip().rstrip("(")))
    for m in ID_LITERAL_RE.finditer(code):
        if ID_SHAPE_RE.match(m.group(1)):
            out.append(_f("EY-APEX-003", rel, line_of(code, m.start()), f"'{m.group(1)}'"))
    cm = CLASS_RE.search(blank)
    if is_cls and cm and cm.group(1).lower() == "class" and not test:
        mods = re.split(r"[;{}]", blank[: cm.end()])[-1]
        if not re.search(r"\bsharing\b", mods, re.I):
            out.append(_f("EY-APEX-004", rel, line_of(blank, cm.start()), cm.group(2)))
    for m in INJECT_RE.finditer(blank):
        if _injectable(m, code, blank):
            out.append(_f("EY-APEX-005", rel, line_of(blank, m.start())))
    if is_cls and not test and "stripinaccessible" not in blank.lower():
        for m in list(SOQL_RE.finditer(blank)) + list(DYN_RE.finditer(blank)):
            end = close_of(blank, m.end() - 1 if m.group(0).endswith("(") else m.start())
            if not SECURE_SOQL_RE.search(code[m.start():end]):
                out.append(_f("EY-APEX-006", rel, line_of(blank, m.start())))
    if test and cm and TESTMETHOD_RE.search(blank, cm.end()) and not ASSERT_RE.search(blank):
        out.append(_f("EY-APEX-007", rel, line_of(blank, cm.start()), cm.group(2)))
    for m in SEEALL_RE.finditer(blank):
        out.append(_f("EY-APEX-008", rel, line_of(blank, m.start())))
    return out


def scan_lwc(text: str, rel: str) -> list[dict]:
    _, blank = strip(text)
    out = [_f("EY-APEX-009", rel, line_of(blank, m.start()), m.group(0).strip(" .=(+")) for m in DOM_RE.finditer(blank)]
    out += [_f("EY-APEX-010", rel, line_of(blank, m.start())) for m in EVAL_RE.finditer(blank)]
    return out


def is_lwc_js(rel: str) -> bool:
    parts = rel.split("/")
    return rel.endswith(".js") and "lwc" in parts[:-1] and "__tests__" not in parts


def scan_builtin(root: Path, files: list[str]) -> tuple[list[dict], dict]:
    findings, counts = [], {"apex": 0, "lwc": 0}
    for rel in files:
        if rel.lower().endswith((".cls", ".trigger")):
            counts["apex"] += 1
            findings += scan_apex(ey.read_text(root / rel), rel)
        elif is_lwc_js(rel):
            counts["lwc"] += 1
            findings += scan_lwc(ey.read_text(root / rel), rel)
    return findings, counts


def analyzer_available() -> bool:
    return bool(shutil.which("sf")) and ey.run(["sf", "code-analyzer", "--help"], timeout=120).returncode == 0


def to_rel(file: str, root: Path, run_dir: str | None) -> str:
    """Code Analyzer location -> POSIX path relative to root (as given when outside root)."""
    if "\\" in file:
        file = PureWindowsPath(file).as_posix()
    p = Path(file)
    if not p.is_absolute():
        p = Path(run_dir or root) / p
    try:
        return p.resolve().relative_to(root).as_posix()
    except ValueError:
        return file


def normalise_sfca(data: dict, root: Path, files: set[str]) -> list[dict]:
    """Code Analyzer v5 JSON (violations[].locations[primaryLocationIndex]) -> envelope findings."""
    out = []
    for v in data.get("violations") or []:
        locs = v.get("locations") or [{}]
        loc = locs[min(int(v.get("primaryLocationIndex") or 0), len(locs) - 1)]
        rel = to_rel(loc["file"], root, data.get("runDir")) if loc.get("file") else None
        if rel and rel not in files:
            continue  # honour --include/--exclude and the standard ignore rules
        rule = f"{v.get('engine', 'sfca')}:{v.get('rule', 'unknown')}"
        line = loc.get("startLine") if isinstance(loc.get("startLine"), int) and loc["startLine"] > 0 else None
        end = loc.get("endLine") if line and isinstance(loc.get("endLine"), int) and loc["endLine"] >= line else line
        res = v.get("resources") or []
        out.append(ey.finding(f"{rule}:{rel}:{line}", rule, SFCA_SEVERITY.get(v.get("severity"), "medium"),
                              str(v.get("message") or rule).strip(), rel, line, end,
                              recommendation=f"See {res[0]}" if res else "", confidence="high"))
    return out


def scan_sfca(root: Path, files: set[str], timeout: int) -> list[dict]:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "results.json"
        r = ey.run(["sf", "code-analyzer", "run", "--workspace", str(root), "--output-file", str(out)],
                   cwd=root, timeout=timeout)
        if not out.is_file():
            raise ey.UsageError(f"sf code-analyzer run wrote no results (exit {r.returncode}): "
                                f"{(r.stderr or r.stdout).strip()[:300]}")
        try:
            data = json.loads(ey.read_text(out))
        except json.JSONDecodeError as e:
            raise ey.UsageError(f"sf code-analyzer output is not JSON: {e}") from e
    return normalise_sfca(data, root, files)


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG)
    ap.add_argument("--engine", choices=["auto", "builtin", "code-analyzer"], default="auto",
                    help="scanner to use (default: auto)")
    ap.add_argument("--timeout", type=int, default=1800, help="seconds allowed for sf code-analyzer (default 1800)")
    args = ap.parse_args(argv)

    def go() -> int:
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        files = ey.iter_files(root, args.include, args.exclude)
        engine = args.engine
        if engine == "auto":
            engine = "code-analyzer" if analyzer_available() else "builtin"
        elif engine == "code-analyzer" and not analyzer_available():
            raise ey.MissingDependency("Salesforce Code Analyzer not found: install the sf CLI, then "
                                       "`sf plugins install code-analyzer`, or use --engine builtin")
        ey.log(args, f"engine: {engine}")
        if engine == "builtin":
            findings, counts = scan_builtin(root, files)
        else:
            findings = scan_sfca(root, set(files), args.timeout)
            counts = {"apex": sum(f.lower().endswith((".cls", ".trigger")) for f in files),
                      "lwc": sum(is_lwc_js(f) for f in files)}
        by_sev, by_rule = Counter(f["severity"] for f in findings), Counter(f["rule"] for f in findings)
        summary = {"engine": engine, "files_scanned": counts, "findings": len(findings),
                   "by_severity": {s: by_sev.get(s, 0) for s in reversed(ey.SEVERITIES)},
                   "by_rule": dict(sorted(by_rule.items()))}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings)
        sev_text = ", ".join(f"{k} {v}" for k, v in summary["by_severity"].items() if v) or "none"
        lines = [f"Engine: {engine}; scanned {counts['apex']} Apex files and {counts['lwc']} LWC JavaScript files",
                 f"Findings: {len(findings)} ({sev_text})",
                 "Fix governor-limit (SOQL/DML in loops) and injection findings first; EY-APEX-006 is low confidence",
                 "Full list: --format json; code scanning: --format sarif"]
        md = ey.render_md(report, "Apex & LWC static scan", lines)
        return ey.emit(args, report, md, SARIF_RULES, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
