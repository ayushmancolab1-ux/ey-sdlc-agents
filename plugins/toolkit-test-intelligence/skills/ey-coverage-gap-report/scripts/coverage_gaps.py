#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Report coverage gaps from Cobertura, JaCoCo, LCOV, Istanbul or Salesforce Apex coverage reports.

Lists files, classes and functions below the threshold, compresses uncovered lines into ranges and,
with --diff-base, measures coverage of the lines changed since that ref (git diff -U0).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-coverage-gap-report", "1.0.0"
EPILOG = """examples:
  python3 scripts/coverage_gaps.py --path . --report coverage.xml                     # Cobertura / JaCoCo
  python3 scripts/coverage_gaps.py --path . --report coverage/lcov.info --format json
  python3 scripts/coverage_gaps.py --path . --report coverage/coverage-final.json --diff-base main
  python3 scripts/coverage_gaps.py --path . --report a.xml --report b.info --threshold 75 --fail-on high
  sf apex run test --code-coverage --json > apex.json && python3 scripts/coverage_gaps.py --report apex.json

formats (auto-detected): Cobertura XML, JaCoCo XML, LCOV, Istanbul coverage-summary.json and
  coverage-final.json, Salesforce Apex coverage JSON (sf apex run test --code-coverage --json)
threshold: --threshold, else profile testing.coverage_threshold, else 80

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error or unknown report format, 3 git missing (--diff-base)
"""
SARIF_RULES = {
    "EY-COV-001": "File line coverage below threshold",
    "EY-COV-002": "Class line coverage below threshold",
    "EY-COV-003": "Function or method below threshold",
    "EY-COV-004": "Diff coverage below threshold",
    "EY-COV-005": "Changed lines not covered by tests",
}


def ranges(lines) -> list[str]:
    """[1, 2, 3, 5, 7, 8] -> ["1-3", "5", "7-8"]."""
    out: list[list[int]] = []
    for n in sorted(set(lines)):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return [f"{a}-{b}" if a != b else str(a) for a, b in out]


def pct(covered: int, total: int) -> float:
    return round(100.0 * covered / total, 2) if total else 100.0


# --------------------------------------------------------------------------
# Parsers. Each returns {path: {"lines": {n: hits}, "classes": [...], "functions": [...], "summary": (c, t)}}
# --------------------------------------------------------------------------
def _rec(data: dict, path: str) -> dict:
    return data.setdefault(path, {"lines": {}, "classes": [], "functions": [], "summary": None})


def _line_counts(lines: dict) -> tuple[int, int]:
    return sum(1 for h in lines.values() if h > 0), len(lines)


def parse_cobertura(root_el, sources_ok) -> dict:
    data: dict = {}
    sources = [s.text.strip() for s in root_el.iter("source") if s.text and s.text.strip()]
    for cls in root_el.iter("class"):
        path = sources_ok(cls.get("filename", ""), sources)
        rec = _rec(data, path)
        lines = {int(ln.get("number")): int(float(ln.get("hits", "0")))
                 for ln in cls.findall("./lines/line")}
        for n, h in lines.items():
            rec["lines"][n] = rec["lines"].get(n, 0) + h
        rec["classes"].append((cls.get("name", path), *_line_counts(lines)))
        for m in cls.findall("./methods/method"):
            ml = {int(ln.get("number")): int(float(ln.get("hits", "0"))) for ln in m.findall("./lines/line")}
            first = min(ml) if ml else None
            rec["functions"].append((m.get("name", "?"), first, *_line_counts(ml)))
    return data


def _counter(el, kind: str = "LINE") -> tuple[int, int]:
    for c in el.findall("counter"):
        if c.get("type") == kind:
            covered, missed = int(c.get("covered", "0")), int(c.get("missed", "0"))
            return covered, covered + missed
    return 0, 0


def parse_jacoco(root_el) -> dict:
    data: dict = {}
    for pkg in root_el.iter("package"):
        pname = pkg.get("name", "")
        for sf in pkg.findall("sourcefile"):
            rec = _rec(data, f"{pname}/{sf.get('name')}".lstrip("/"))
            for ln in sf.findall("line"):
                n, ci = int(ln.get("nr")), int(ln.get("ci", "0"))
                rec["lines"][n] = rec["lines"].get(n, 0) + (1 if ci > 0 else 0)
        for cls in pkg.findall("class"):
            rec = _rec(data, f"{pname}/{cls.get('sourcefilename', '')}".lstrip("/"))
            rec["classes"].append((cls.get("name", "").replace("/", "."), *_counter(cls)))
            for m in cls.findall("method"):
                line = int(m.get("line")) if m.get("line") else None
                rec["functions"].append((m.get("name", "?"), line, *_counter(m)))
    return data


def parse_lcov(text: str) -> dict:
    data: dict = {}
    rec, fn_lines = None, {}
    for raw in text.splitlines():
        key, _, val = raw.strip().partition(":")
        if key == "SF":
            rec, fn_lines = _rec(data, val), {}
        elif rec is None:
            continue
        elif key == "DA":
            parts = val.split(",")
            n, h = int(parts[0]), int(float(parts[1]))
            rec["lines"][n] = rec["lines"].get(n, 0) + h
        elif key == "FN":
            line, _, name = val.partition(",")
            fn_lines[name] = int(line)
        elif key == "FNDA":
            hits, _, name = val.partition(",")
            rec["functions"].append((name, fn_lines.get(name), 1 if int(float(hits)) > 0 else 0, 1))
        elif key == "end_of_record":
            rec = None
    return data


def parse_istanbul_final(obj: dict) -> dict:
    data: dict = {}
    for key, fc in obj.items():
        rec = _rec(data, fc.get("path", key))
        for sid, loc in fc.get("statementMap", {}).items():
            n = loc["start"]["line"]
            rec["lines"][n] = max(rec["lines"].get(n, 0), int(fc.get("s", {}).get(sid, 0)))
        for fid, fn in fc.get("fnMap", {}).items():
            line = (fn.get("decl") or fn.get("loc") or {}).get("start", {}).get("line")
            rec["functions"].append((fn.get("name", "?"), line, 1 if fc.get("f", {}).get(fid, 0) else 0, 1))
    return data


def parse_istanbul_summary(obj: dict) -> dict:
    data: dict = {}
    for key, fc in obj.items():
        if key != "total" and isinstance(fc, dict) and "lines" in fc:
            _rec(data, key)["summary"] = (int(fc["lines"].get("covered", 0)), int(fc["lines"].get("total", 0)))
    return data


def parse_apex(obj: dict) -> dict:
    data: dict = {}
    for item in obj["result"]["coverage"]["coverage"]:
        name = item.get("name", "?")
        rec = _rec(data, f"apex:{name}")
        rec["lines"] = {int(k): int(v) for k, v in (item.get("lines") or {}).items()}
        if not rec["lines"] and item.get("totalLines"):
            rec["summary"] = (int(item.get("totalCovered", 0)), int(item["totalLines"]))
    return data


def detect_and_parse(path: Path, sources_ok) -> tuple[str, dict]:
    """Return (format, data). Raises UsageError for unknown or unreadable reports."""
    if not path.is_file():
        raise ey.UsageError(f"--report {path} not found")
    text = ey.read_text(path)
    stripped = text.lstrip("﻿ \t\r\n")
    if stripped.startswith("<"):
        try:
            el = ey.safe_xml_fromstring(stripped)
        except (SyntaxError, ValueError) as e:  # ET.ParseError or a rejected DTD
            raise ey.UsageError(f"{path}: invalid XML ({e})") from e
        if el.tag == "coverage":
            return "cobertura", parse_cobertura(el, sources_ok)
        if el.tag == "report":
            return "jacoco", parse_jacoco(el)
    elif stripped.startswith(("{", "[")):
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as e:
            raise ey.UsageError(f"{path}: invalid JSON ({e})") from e
        if isinstance(obj, dict):
            cov = (obj.get("result") or {}).get("coverage") if isinstance(obj.get("result"), dict) else None
            if isinstance(cov, dict) and isinstance(cov.get("coverage"), list):
                return "apex", parse_apex(obj)
            vals = [v for v in obj.values() if isinstance(v, dict)]
            if vals and all("statementMap" in v for v in vals):
                return "istanbul-final", parse_istanbul_final(obj)
            if isinstance(obj.get("total"), dict) and "lines" in obj["total"]:
                return "istanbul-summary", parse_istanbul_summary(obj)
    elif re.search(r"^SF:", text, re.M):
        return "lcov", parse_lcov(text)
    raise ey.UsageError(f"{path}: unknown coverage format (expected Cobertura, JaCoCo, LCOV, Istanbul or Apex JSON)")


# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
class Resolver:
    """Turns report paths (absolute, source-relative, package-relative, Apex names) into repo-relative POSIX."""

    def __init__(self, root: Path):
        self.root = root
        self.root_s = root.as_posix().rstrip("/")
        self._files: list[str] | None = None

    def files(self) -> list[str]:
        if self._files is None:
            self._files = ey.iter_files(self.root)
        return self._files

    def norm(self, p: str) -> str:
        p = p.replace("\\", "/")
        if p.lower().startswith(self.root_s.lower() + "/"):
            p = p[len(self.root_s) + 1:]
        return p[2:] if p.startswith("./") else p

    def __call__(self, p: str, sources: list[str] | None = None) -> str:
        if p.startswith("apex:"):
            name = p[5:]
            for cand in (f"{name}.cls", f"{name}.trigger"):
                hit = self._suffix(cand)
                if hit:
                    return hit
            return f"{name}.cls"
        p = self.norm(p)
        for src in sources or []:
            cand = self.norm(f"{src.rstrip('/')}/{p}")
            if (self.root / cand).is_file():
                return cand
        if (self.root / p).is_file() or Path(p).is_absolute():
            return p
        return self._suffix(p) or p

    def _suffix(self, p: str) -> str | None:
        hits = [f for f in self.files() if f == p or f.endswith("/" + p)]
        return hits[0] if len(hits) == 1 else None


def merge(into: dict, data: dict, resolve) -> None:
    for raw, rec in data.items():
        path = resolve(raw)
        tgt = _rec(into, path)
        for n, h in rec["lines"].items():
            tgt["lines"][n] = tgt["lines"].get(n, 0) + h
        tgt["classes"] += rec["classes"]
        tgt["functions"] += rec["functions"]
        if rec["summary"] and not tgt["lines"]:
            tgt["summary"] = rec["summary"]


# --------------------------------------------------------------------------
# Diff coverage
# --------------------------------------------------------------------------
HUNK_RE = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")


def parse_diff(text: str) -> dict[str, set[int]]:
    """Added/changed line numbers per file from `git diff -U0` output."""
    added: dict[str, set[int]] = {}
    path = None
    for line in text.splitlines():
        if line.startswith("+++ "):
            tgt = line[4:].strip()
            path = None if tgt == "/dev/null" else (tgt[2:] if tgt.startswith("b/") else tgt)
        elif path and (m := HUNK_RE.match(line)):
            start, n = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
            added.setdefault(path, set()).update(range(start, start + n))
    return added


def _match(path: str, cov: dict) -> str | None:
    if path in cov:
        return path
    hits = [c for c in cov if path.endswith("/" + c) or c.endswith("/" + path)]
    return hits[0] if len(hits) == 1 else None


def diff_coverage(added: dict[str, set[int]], cov: dict, threshold: float, base: str):
    findings, files, missing = [], [], []
    tot_cov = tot = 0
    for path in sorted(added):
        key = _match(path, cov)
        if key is None:
            missing.append(path)
            continue
        lines = cov[key]["lines"]
        coverable = sorted(n for n in added[path] if n in lines)
        if not coverable:
            continue
        unc = [n for n in coverable if lines[n] == 0]
        c = len(coverable) - len(unc)
        tot_cov, tot = tot_cov + c, tot + len(coverable)
        files.append({"file": path, "changed_coverable": len(coverable), "covered": c,
                      "pct": pct(c, len(coverable)), "uncovered_ranges": ranges(unc)})
        if unc:
            findings.append(ey.finding(
                f"EY-COV-005:{path}:{unc[0]}", "EY-COV-005", "medium",
                f"{len(unc)} changed line(s) not covered: {', '.join(ranges(unc)[:10])}", path, unc[0], max(unc),
                "Add or extend a test that exercises these changed lines."))
    dpct = pct(tot_cov, tot)
    if tot and dpct < threshold:
        findings.append(ey.finding(
            "EY-COV-004:diff", "EY-COV-004", "high",
            f"Diff coverage {dpct}% is below the {threshold}% threshold ({tot_cov}/{tot} changed lines since {base})",
            None, None, None, "Cover the changed lines listed in EY-COV-005 findings before merging."))
    summary = {"base": base, "changed_coverable_lines": tot, "covered": tot_cov, "pct": dpct if tot else None}
    return findings, summary, {"files": files, "not_in_report": missing}


# --------------------------------------------------------------------------
# Gap analysis
# --------------------------------------------------------------------------
def analyse(cov: dict, threshold: float):
    findings, files = [], []
    classes_below = functions_below = 0
    for path in sorted(cov):
        rec = cov[path]
        c, t = _line_counts(rec["lines"]) if rec["lines"] else (rec["summary"] or (0, 0))
        p = pct(c, t)
        unc = ranges(n for n, h in rec["lines"].items() if h == 0)
        files.append({"file": path, "pct": p, "covered": c, "total": t, "uncovered_ranges": unc})
        if t and p < threshold:
            first = min((n for n, h in rec["lines"].items() if h == 0), default=None)
            more = f"; uncovered lines {', '.join(unc[:8])}" + (" …" if len(unc) > 8 else "") if unc else ""
            findings.append(ey.finding(
                f"EY-COV-001:{path}", "EY-COV-001", "high" if p < threshold / 2 else "medium",
                f"Line coverage {p}% ({c}/{t}) is below {threshold}%{more}", path, first, None,
                "Add tests for the uncovered ranges, starting with the largest and the most business-critical."))
        if len(rec["classes"]) > 1:  # a single class per file would only repeat EY-COV-001
            for name, cc, ct in rec["classes"]:
                if ct and pct(cc, ct) < threshold:
                    classes_below += 1
                    findings.append(ey.finding(
                        f"EY-COV-002:{path}:{name}", "EY-COV-002", "low",
                        f"Class {name} line coverage {pct(cc, ct)}% ({cc}/{ct}) is below {threshold}%", path,
                        None, None, "Add tests for this class."))
        for name, line, fc, ft in rec["functions"]:
            if ft and pct(fc, ft) < threshold:
                functions_below += 1
                what = "never called by tests" if fc == 0 else f"line coverage {pct(fc, ft)}% ({fc}/{ft})"
                findings.append(ey.finding(
                    f"EY-COV-003:{path}:{name}:{line}", "EY-COV-003", "low", f"Function {name} {what}",
                    path, line, None, "Add a test that calls this function, including its edge cases."))
    files.sort(key=lambda f: (f["pct"], f["file"]))
    return findings, files, classes_below, functions_below


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG)
    ap.add_argument("--report", action="append", default=[], metavar="FILE",
                    help="coverage report file (repeatable, required); relative paths resolve from the cwd")
    ap.add_argument("--threshold", type=float, help="minimum line coverage %% (default: profile, else 80)")
    ap.add_argument("--diff-base", metavar="REF", help="also measure coverage of lines changed since REF")
    args = ap.parse_args(argv)

    def go() -> int:
        if not args.report:
            raise ey.UsageError("at least one --report FILE is required")
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        threshold = args.threshold if args.threshold is not None else float(
            ey.profile_get(profile, "testing.coverage_threshold", 80))
        if not 0 <= threshold <= 100:
            raise ey.UsageError("--threshold must be between 0 and 100")
        resolve = Resolver(root)
        cov: dict = {}
        formats = []
        for rp in args.report:
            fmt, data = detect_and_parse(Path(rp), resolve)
            formats.append(fmt)
            merge(cov, data, resolve)
            ey.log(args, f"{rp}: {fmt}, {len(data)} file(s)")
        if args.include or args.exclude:
            cov = {k: v for k, v in cov.items()
                   if (not args.include or any(ey._glob_match(k, g) for g in args.include))
                   and not any(ey._glob_match(k, g) for g in args.exclude)}
        findings, files, cls_below, fn_below = analyse(cov, threshold)
        c = sum(f["covered"] for f in files)
        t = sum(f["total"] for f in files)
        summary = {"formats": sorted(set(formats)), "threshold": threshold, "files": len(files),
                   "lines_total": t, "lines_covered": c, "line_pct": pct(c, t),
                   "files_below": sum(1 for f in files if f["total"] and f["pct"] < threshold),
                   "classes_below": cls_below, "functions_below": fn_below, "diff": None}
        artifacts: dict = {"files": files}
        if args.diff_base:
            added = parse_diff(ey.git(["diff", "-U0", "--no-color", "--no-ext-diff", args.diff_base, "--"], root))
            dfind, summary["diff"], artifacts["diff"] = diff_coverage(added, cov, threshold, args.diff_base)
            findings += dfind
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts)
        d = summary["diff"]
        lines = [f"Reports: {', '.join(summary['formats'])}; {len(files)} files, line coverage "
                 f"{summary['line_pct']}% ({c}/{t}); threshold {threshold}%",
                 f"Below threshold: {summary['files_below']} files, {cls_below} classes, {fn_below} functions",
                 (f"Diff coverage since {d['base']}: {d['pct']}% of {d['changed_coverable_lines']} changed lines"
                  if d and d["pct"] is not None else
                  f"Diff coverage since {d['base']}: no changed coverable lines" if d else
                  "Diff coverage: not requested (use --diff-base main)"),
                 "Uncovered line ranges per file are in artifacts.files (JSON)"]
        md = ey.render_md(report, "Coverage gap report", lines)
        return ey.emit(args, report, md, SARIF_RULES, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
