#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["lizard>=1.17"]  # optional at runtime: used when importable, stdlib fallback otherwise
# ///
"""Measure file size, function length, cyclomatic complexity and duplicated blocks, then rank hotspots.

Python complexity comes from the `ast` module. Java, JavaScript/TypeScript, C#, Go and Apex use a
decision-point count (if, for, while, case, catch, &&, ||, ?:) inside brace-delimited function bodies,
or `lizard` when it is installed. Hotspot score = CC x function length x churn (commits touching the
file, from git when --path is inside a repository; otherwise churn is 1).
"""
from __future__ import annotations

import ast
import hashlib
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

try:  # optional, higher-accuracy parser for brace languages
    import lizard  # type: ignore[import-not-found]
except ImportError:
    lizard = None

TOOL, VERSION = "ey-code-health-scan", "1.0.0"
EPILOG = """examples:
  python3 scripts/code_health.py --path .                         # markdown summary + hotspots
  python3 scripts/code_health.py --path . --format json --top 20  # full metrics
  python3 scripts/code_health.py --path . --min-dup-lines 8 --include "src/**"
  python3 scripts/code_health.py --path . --format sarif --output health.sarif --fail-on high

thresholds (profile key code_health in .ey-agents/profile.yaml, defaults shown):
  code_health:
    cc_warn: 10          # function CC above this -> medium
    cc_high: 20          # function CC above this -> high
    function_lines: 60   # longer functions -> low
    file_lines: 500      # longer files -> low
    min_dup_lines: 6     # duplicate window size (the --min-dup-lines flag wins)

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error
"""

LANGS = {".py": "python", ".java": "java", ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript",
         ".cjs": "javascript", ".ts": "typescript", ".tsx": "typescript", ".cs": "csharp", ".go": "go",
         ".cls": "apex", ".trigger": "apex"}
LIZARD_EXT = {".java", ".js", ".jsx", ".ts", ".tsx", ".cs", ".go"}  # Apex is not a lizard language
DEFAULTS = {"cc_warn": 10, "cc_high": 20, "function_lines": 60, "file_lines": 500, "min_dup_lines": 6}
SARIF_RULES = {"EY-CH-001": "Function cyclomatic complexity above threshold",
               "EY-CH-002": "Function longer than threshold",
               "EY-CH-003": "File longer than threshold",
               "EY-CH-004": "Duplicated code block"}
MAX_BYTES = 1_000_000

# ---------------------------------------------------------------- lexing
CONTROL = {"if", "else", "for", "foreach", "while", "do", "switch", "catch", "try", "finally", "using", "lock",
           "fixed", "synchronized", "return", "new", "class", "interface", "enum", "struct", "namespace",
           "select", "throw", "await", "typeof", "sizeof", "when", "case", "default"}
DECISION = re.compile(r"\b(?:if|for|foreach|while|case|catch)\b|&&|\|\||(?<!\?)\?(?![.?:>,)\]]|\s*(?:extends|super)\b)")
FUNC_HEAD = re.compile(r"([A-Za-z_$][\w$]*)\s*(?:<[^<>]*>)?\s*\((?:[^()]|\([^()]*\))*\)\s*[^(){};=]*$")
GO_FUNC = re.compile(r"^\s*func\s*(?:\([^)]*\)\s*)?([A-Za-z_]\w*)?")
ARROW_NAME = re.compile(r"([A-Za-z_$][\w$]*)\s*[:=]\s*(?:async\s*)?(?:\([^()]*\)|[A-Za-z_$][\w$]*)\s*"
                        r"(?::[^=]*)?(?:=>|->)\s*$")


def strip_code(text: str, lang: str, mask: bool = False) -> str:
    """Blank out comments and string literals, keeping newlines so line numbers survive.

    mask=True replaces each string with "S" and is used for duplication (literals masked, not erased).
    """
    out, i, n = [], 0, len(text)
    hash_comment = lang == "python"
    quotes = "\"'`" if lang in ("javascript", "typescript", "go") else "\"'"
    while i < n:
        c = text[i]
        if hash_comment and c == "#":
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif not hash_comment and text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif not hash_comment and text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("\n" * text.count("\n", i, j))
            i = j
        elif c in quotes:
            triple = lang == "python" and text.startswith(c * 3, i)
            end = c * 3 if triple else c
            j = i + len(end)
            while j < n:
                if text[j] == "\\" and c != "`":
                    j += 2
                    continue
                if text.startswith(end, j):
                    break
                if text[j] == "\n" and not triple and c != "`":
                    break  # unterminated single-line string
                j += 1
            j = min(n, j + len(end))
            body = text[i:j]
            out.append(("S" if mask else " ") + "\n" * body.count("\n"))
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _matching_brace(code: str, start: int) -> int:
    depth = 0
    for k in range(start, len(code)):
        if code[k] == "{":
            depth += 1
        elif code[k] == "}":
            depth -= 1
            if depth == 0:
                return k
    return len(code) - 1


def _func_name(header: str, lang: str) -> str | None:
    """Function name for a block header, '(anonymous)' for lambdas, None when it is not a function."""
    h = " ".join(header.split())
    if lang == "go":  # Go has no semicolons, so the header may include earlier lines
        funcs = [m.start() for m in re.finditer(r"\bfunc\b", h)]
        if not funcs:
            return None
        m = GO_FUNC.match(h[funcs[-1]:])
        return m.group(1) if m and m.group(1) else "(anonymous)"
    if not h:
        return None
    first = re.match(r"[A-Za-z_$][\w$]*", h)
    if first and first.group(0) == "trigger":  # Apex: trigger Name on SObject (events)
        return h.split()[1] if len(h.split()) > 1 else None
    if h.endswith(("=>", "->")):
        m = ARROW_NAME.search(h)
        return m.group(1) if m else "(anonymous)"
    if first and first.group(0) in CONTROL - {"new", "return", "await"}:
        return None
    m = FUNC_HEAD.search(h)
    if not m:
        return None
    name = m.group(1)
    if name in CONTROL or {"try", "else", "do", "finally"} & set(re.findall(r"\w+", h[m.end(1):])):
        return None  # a control block, possibly after a statement without a semicolon
    if re.search(rf"\bnew\s+{re.escape(name)}$", h[: m.end(1)]):
        return None  # anonymous class body
    return "(anonymous)" if name == "function" else name


def brace_functions(text: str, lang: str) -> list[dict]:
    """Functions in a brace language with their CC computed from decision points."""
    code = strip_code(text, lang)
    starts = [0]  # line start offsets
    for k, ch in enumerate(code):
        if ch == "\n":
            starts.append(k + 1)

    def line_of(off: int) -> int:
        lo, hi = 0, len(starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if starts[mid] <= off:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    spans = []
    for m in re.finditer(r"\{", code):
        k = m.start()
        lead = max(code.rfind(";", 0, k), code.rfind("{", 0, k), code.rfind("}", 0, k))
        name = _func_name(code[lead + 1 : k], lang)
        if name:
            at = code.rfind(name, lead + 1, k)
            spans.append((k, _matching_brace(code, k), name, at if at >= 0 else k))
    funcs = []
    for k, end, name, head in spans:
        body = list(code[k : end + 1])
        for k2, end2, *_ in spans:  # nested functions count for themselves only
            if k < k2 and end2 <= end:
                body[k2 - k : end2 - k + 1] = " " * (end2 - k2 + 1)
        funcs.append({"name": name, "line": line_of(head), "end_line": line_of(end),
                      "cc": 1 + len(DECISION.findall("".join(body)))})
    return funcs


class _CC(ast.NodeVisitor):
    """McCabe complexity of one function body; nested defs and classes are measured separately."""

    def __init__(self):
        self.n = 1

    def generic_visit(self, node):
        if isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.ExceptHandler,
                             ast.Assert)):
            self.n += 1
        elif isinstance(node, ast.BoolOp):
            self.n += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            self.n += 1 + len(node.ifs)
        elif isinstance(node, ast.match_case):
            self.n += 1
        super().generic_visit(node)

    def visit_FunctionDef(self, node):  # noqa: N802 - ast visitor API
        pass

    visit_AsyncFunctionDef = visit_ClassDef = visit_FunctionDef  # noqa: N815


def python_functions(text: str) -> list[dict]:
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            v = _CC()
            for stmt in node.body:
                v.visit(stmt)
            out.append({"name": node.name, "line": node.lineno, "end_line": node.end_lineno or node.lineno,
                        "cc": v.n})
    return sorted(out, key=lambda f: f["line"])


def lizard_functions(rel: str, text: str) -> list[dict]:
    info = lizard.analyze_file.analyze_source_code(rel, text)
    return [{"name": f.name, "line": f.start_line, "end_line": f.end_line, "cc": f.cyclomatic_complexity}
            for f in info.function_list]


# ---------------------------------------------------------------- duplication
def norm_lines(text: str, lang: str) -> list[tuple[int, str]]:
    """(line number, normalised text) for lines with code: no whitespace or comments, literals masked."""
    out = []
    for no, line in enumerate(strip_code(text, lang, mask=True).splitlines(), 1):
        line = re.sub(r"\b\d[\w.]*\b", "0", re.sub(r"\s+", "", line))
        if re.search(r"[A-Za-z0-9]", line):
            out.append((no, line))
    return out


def find_clones(norm: dict[str, list[tuple[int, str]]], w: int) -> tuple[list[dict], int]:
    """Clone groups via a rolling (Rabin-Karp) hash over windows of w normalised lines."""
    base, mod = 1_000_003, (1 << 61) - 1
    top = pow(base, w - 1, mod)
    windows: dict[int, list[tuple[str, int]]] = defaultdict(list)
    for rel in sorted(norm):
        hs = [int.from_bytes(hashlib.blake2b(t.encode(), digest_size=8).digest(), "big") for _, t in norm[rel]]
        h = 0
        for i, x in enumerate(hs):
            if i >= w:
                h = (h - hs[i - w] * top) % mod
            h = (h * base + x) % mod
            if i >= w - 1:
                windows[h].append((rel, i - w + 1))
    entries = []
    for locs in windows.values():
        by_text: dict[tuple, list] = defaultdict(list)  # guard against hash collisions
        for rel, i in locs:
            by_text[tuple(t for _, t in norm[rel][i : i + w])].append((rel, i))
        for group in by_text.values():
            kept: list[tuple[str, int]] = []
            for rel, i in group:  # drop overlapping repeats within one file
                if not any(r == rel and abs(i - j) < w for r, j in kept):
                    kept.append((rel, i))
            if len(kept) > 1:
                entries.append(tuple(kept))
    groups, tails = [], {}
    for locs in sorted(entries, key=lambda e: e[0]):
        prev = tuple((r, i - 1) for r, i in locs)
        g = tails.pop(prev, None)
        if g is None:
            g = {"locs": list(locs), "length": w}
            groups.append(g)
        else:
            g["length"] += 1
        tails[locs] = g
    dup = set()
    result = []
    for g in groups:
        occ = []
        for rel, i in g["locs"]:
            span = norm[rel][i : i + g["length"]]
            dup.update((rel, j) for j in range(i, i + g["length"]))
            occ.append({"file": rel, "line": span[0][0], "end_line": span[-1][0]})
        result.append({"lines": g["length"], "occurrences": occ})
    result.sort(key=lambda g: (-g["lines"], g["occurrences"][0]["file"], g["occurrences"][0]["line"]))
    return result, len(dup)


# ---------------------------------------------------------------- churn, thresholds
def churn(root: Path) -> dict[str, int] | None:
    """Commits touching each file (paths relative to root), or None without git and a repository."""
    if not ey.has_git_repo(root):
        return None
    # shortcut: whole history; add a --since window if large repositories get slow
    r = ey.run(["git", "log", "--format=", "--name-only", "--relative", "--", "."], cwd=root, timeout=120)
    if r.returncode != 0:  # e.g. a repository without commits
        return None
    return dict(Counter(x.strip() for x in r.stdout.splitlines() if x.strip()))


def thresholds(profile: dict, min_dup: int | None) -> dict:
    t = dict(DEFAULTS)
    cfg = ey.profile_get(profile, "code_health", {})
    if not isinstance(cfg, dict):
        raise ey.UsageError("profile key code_health must be a mapping")
    for k in DEFAULTS:
        if k in cfg:
            t[k] = cfg[k]
    if min_dup is not None:
        t["min_dup_lines"] = min_dup
    for k, v in t.items():
        if not isinstance(v, int) or isinstance(v, bool) or v < 1:
            raise ey.UsageError(f"code_health.{k} must be a positive integer, got {v!r}")
    if t["min_dup_lines"] < 2:
        raise ey.UsageError("--min-dup-lines must be at least 2")
    return t


def analyse(root: Path, files: list[str], t: dict) -> tuple[list[dict], list[dict], dict]:
    """Per-file and per-function metrics plus normalised lines for duplication."""
    file_rows, funcs, norm = [], [], {}
    for rel in files:
        p = root / rel
        try:
            if p.stat().st_size > MAX_BYTES:
                continue
            text = ey.read_text(p)
        except OSError:
            continue
        lang = LANGS[p.suffix.lower()]
        if lang == "python":
            fs = python_functions(text)
        elif lizard is not None and p.suffix.lower() in LIZARD_EXT:
            fs = lizard_functions(rel, text)
        else:
            fs = brace_functions(text, lang)
        for f in fs:
            f.update(file=rel, length=f["end_line"] - f["line"] + 1)
        funcs += fs
        norm[rel] = norm_lines(text, lang)
        file_rows.append({"file": rel, "language": lang, "lines": len(text.splitlines()),
                          "code_lines": len(norm[rel]), "functions": len(fs),
                          "max_cc": max((f["cc"] for f in fs), default=0)})
    return file_rows, funcs, norm


def make_findings(file_rows: list[dict], funcs: list[dict], clones: list[dict], t: dict) -> list[dict]:
    out = []
    for f in funcs:
        where = f"{f['file']}:{f['line']}"
        if f["cc"] > t["cc_warn"]:
            sev = "high" if f["cc"] > t["cc_high"] else "medium"
            out.append(ey.finding(f"EY-CH-001:{where}:{f['name']}", "EY-CH-001", sev,
                                  f"{f['name']} has cyclomatic complexity {f['cc']} (threshold {t['cc_warn']})",
                                  f["file"], f["line"], f["end_line"],
                                  "Split the function: extract branches into named helpers or use a lookup table.",
                                  symbol=f["name"], value=f["cc"]))
        if f["length"] > t["function_lines"]:
            out.append(ey.finding(f"EY-CH-002:{where}:{f['name']}", "EY-CH-002", "low",
                                  f"{f['name']} is {f['length']} lines long (threshold {t['function_lines']})",
                                  f["file"], f["line"], f["end_line"],
                                  "Extract cohesive steps into smaller functions.", symbol=f["name"],
                                  value=f["length"]))
    for r in file_rows:
        if r["lines"] > t["file_lines"]:
            out.append(ey.finding(f"EY-CH-003:{r['file']}", "EY-CH-003", "low",
                                  f"File has {r['lines']} lines (threshold {t['file_lines']})", r["file"], 1,
                                  r["lines"], "Split the file by responsibility.", value=r["lines"]))
    for g in clones:
        first, rest = g["occurrences"][0], g["occurrences"][1:]
        others = ", ".join(f"{o['file']}:{o['line']}" for o in rest)
        out.append(ey.finding(f"EY-CH-004:{first['file']}:{first['line']}", "EY-CH-004", "low",
                              f"{g['lines']} duplicated lines, also at {others}", first["file"], first["line"],
                              first["end_line"], "Extract the shared logic into one function or module.",
                              confidence="medium", occurrences=g["occurrences"]))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG)
    ap.add_argument("--top", type=int, default=10, metavar="N", help="number of hotspots to list (default 10)")
    ap.add_argument("--min-dup-lines", type=int, default=None, metavar="N",
                    help="minimum duplicated block size in code lines (default 6, or code_health.min_dup_lines)")
    args = ap.parse_args(argv)

    def go() -> int:
        if args.top < 0:
            raise ey.UsageError("--top must be >= 0")
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        t = thresholds(profile, args.min_dup_lines)
        files = ey.iter_files(root, args.include, args.exclude, suffixes=tuple(LANGS))
        ey.log(args, f"analysing {len(files)} files")
        file_rows, funcs, norm = analyse(root, files, t)
        clones, dup_lines = find_clones(norm, t["min_dup_lines"])
        commits = churn(root)
        for f in funcs:
            f["churn"] = max(1, (commits or {}).get(f["file"], 0))
            f["score"] = f["cc"] * f["length"] * f["churn"]
        ranked = sorted(funcs, key=lambda f: (-f["score"], f["file"], f["line"]))
        hotspots = [{k: f[k] for k in ("name", "file", "line", "cc", "length", "churn", "score")}
                    for f in ranked[: args.top]]
        findings = make_findings(file_rows, funcs, clones, t)
        code_lines = sum(r["code_lines"] for r in file_rows)
        ccs = [f["cc"] for f in funcs]
        by_sev = Counter(f["severity"] for f in findings)
        summary = {
            "files": len(file_rows), "functions": len(funcs),
            "avg_cc": round(sum(ccs) / len(ccs), 2) if ccs else 0, "max_cc": max(ccs, default=0),
            "code_lines": code_lines, "duplicated_lines": dup_lines,
            "duplication_pct": round(100 * dup_lines / code_lines, 2) if code_lines else 0,
            "clone_groups": len(clones), "hotspots": hotspots,
            "churn_source": "git" if commits is not None else "none",
            "engine": "lizard" if lizard is not None else "builtin",
            "by_language": dict(sorted(Counter(r["language"] for r in file_rows).items())),
            "by_severity": {s: by_sev.get(s, 0) for s in reversed(ey.SEVERITIES)}, "thresholds": t,
        }
        artifacts = {"files": file_rows, "clone_groups": clones,
                     "functions": [{k: f[k] for k in ("name", "file", "line", "end_line", "cc", "length", "churn",
                                                      "score")} for f in ranked]}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts)
        top = hotspots[0] if hotspots else None
        sev_text = ", ".join(f"{k} {v}" for k, v in summary["by_severity"].items() if v)
        lines = [f"Scanned {summary['files']} files and {summary['functions']} functions; "
                 f"average CC {summary['avg_cc']}, max CC {summary['max_cc']}",
                 f"Duplication: {summary['duplication_pct']}% of {code_lines} code lines "
                 f"in {len(clones)} clone groups (window {t['min_dup_lines']} lines)",
                 (f"Top hotspot: {top['name']} in `{top['file']}:{top['line']}` (score {top['score']})"
                  if top else "No functions found"),
                 f"Findings: {len(findings)} ({sev_text or 'none'}); churn from {summary['churn_source']}"]
        md = ey.render_md(report, "Code health scan", lines)
        if hotspots:
            md += "\n## Hotspots\n\n| Function | Location | CC | Lines | Churn | Score |\n|---|---|---|---|---|---|\n"
            md += "".join(f"| {h['name']} | `{h['file']}:{h['line']}` | {h['cc']} | {h['length']} | {h['churn']} "
                          f"| {h['score']} |\n" for h in hotspots)
        return ey.emit(args, report, md, SARIF_RULES, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
