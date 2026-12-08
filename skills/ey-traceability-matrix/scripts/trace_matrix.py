#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Build a requirements traceability matrix: story IDs -> commits, changed files and tests.

Stories come from requirement markdown (headings and lines that start with an ID) and/or a Jira CSV
export. Commits link when their message mentions the ID; tests link when a test file carries the ID
in a tag, annotation or comment (@Tag("STORY-1"), // STORY-1, # STORY-1).
"""
from __future__ import annotations

import csv
import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-traceability-matrix", "1.0.0"
EPILOG = """examples:
  python3 scripts/trace_matrix.py --path .                              # markdown summary + matrix
  python3 scripts/trace_matrix.py --path . --format json --since v1.2.0
  python3 scripts/trace_matrix.py --path . --stories-csv jira-export.csv --csv rtm.csv
  python3 scripts/trace_matrix.py --path . --save --fail-on medium      # gate evidence

inputs (relative to --path unless absolute):
  --stories DIR       requirement markdown (default docs/sdlc/requirements); IDs in headings
                      ("### STORY-1: Title") and at the start of lines ("- STORY-2: Title")
  --stories-csv FILE  Jira export; uses the "Issue key" (or "Key") and "Summary" columns
  --id-pattern REGEX  default: profile integrations.issue_key_pattern, else [A-Z]+-\\d+

outputs:
  --output FILE / stdout   the report (md: summary, findings, matrix; json: envelope)
  --csv FILE               also write the matrix as CSV
  --save                   also write traceability.csv and traceability.md (plus the timestamped
                           report) under <paths.reports>/ey-traceability-matrix/

rules: EY-RTM-001 story without tests (medium), EY-RTM-002 test references an unknown story (low),
       EY-RTM-003 story without commits (low; only in a git repository)

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error (no stories, bad regex, bad --since),
3 git missing
"""

DEFAULT_ID_PATTERN = r"[A-Z]+-\d+"
TEST_NAME = re.compile(r"(Tests?\.(java|cls|kt|cs)$|_test\.py$|^test_.*\.py$|\.(test|spec)\.[cm]?[jt]sx?$)")
TEST_DIRS = {"test", "tests", "__tests__"}
COMMENT = re.compile(r"(?://|/\*|#|^\s*\*)(.*)$")
ANNOTATION = re.compile(r"@[\w.]+\(([^)]*)\)")
CSV_COLUMNS = ["story_id", "title", "source", "status", "tests", "commits", "files"]


def id_regex(pattern: str) -> re.Pattern:
    try:
        re.compile(pattern)
    except re.error as e:
        raise ey.UsageError(f"invalid --id-pattern {pattern!r}: {e}") from e
    return re.compile(rf"(?<![A-Za-z0-9_])(?:{pattern})(?![A-Za-z0-9_])")


def is_test_file(rel: str) -> bool:
    parts = rel.split("/")
    return bool(TEST_NAME.search(parts[-1])) or any(p in TEST_DIRS for p in parts[:-1])


def stories_from_markdown(text: str, rel: str, rx: re.Pattern) -> list[dict]:
    out = []
    for no, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith("#"):
            m = rx.search(s.lstrip("#"))
        else:
            body = re.sub(r"^(?:[-*+]\s+)?(?:\*\*)?", "", s)
            m = rx.match(body)
        if m:
            title = (m.string[m.end():]).strip(" *:-–—\t")
            out.append({"id": m.group(0), "title": title, "file": rel, "line": no})
    return out


def stories_from_csv(text: str, rel: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    cols = {c.strip().lower(): c for c in reader.fieldnames or []}
    key = cols.get("issue key") or cols.get("key")
    if not key:
        raise ey.UsageError(f"{rel}: no 'Issue key' or 'Key' column (found: {', '.join(cols.values()) or 'none'})")
    summ = cols.get("summary")
    out = []
    for row in reader:
        sid = (row.get(key) or "").strip()
        if sid:
            out.append({"id": sid, "title": (row.get(summ) or "").strip() if summ else "", "file": rel,
                        "line": reader.line_num})
    return out


def test_refs(text: str, rx: re.Pattern) -> dict[str, int]:
    """IDs mentioned in comments or annotations, with the first line of each."""
    refs: dict[str, int] = {}
    for no, line in enumerate(text.splitlines(), 1):
        parts = [m.group(1) for m in ANNOTATION.finditer(line)]
        c = COMMENT.search(line)
        if c:
            parts.append(c.group(1))
        for part in parts:
            for m in rx.finditer(part):
                refs.setdefault(m.group(0), no)
    return refs


def read_commits(root: Path, since: str | None) -> list[dict]:
    args = ["log", "--format=%x1e%H%x1f%s%x1f%b%x1f", "--name-only"]
    raw = ey.git([*args, f"{since}..HEAD"] if since else args, root, timeout=300)
    out = []
    for rec in raw.split("\x1e"):
        parts = rec.split("\x1f")
        if len(parts) == 4:
            out.append({"sha": parts[0].strip(), "message": f"{parts[1]}\n{parts[2]}",
                        "files": [f.strip() for f in parts[3].splitlines() if f.strip()]})
    return out


def git_state(root: Path) -> bool:
    """True inside a git work tree; raises MissingDependency when git itself is missing."""
    r = ey.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root, timeout=30)
    return r.returncode == 0 and r.stdout.strip() == "true"


def rel_or_name(p: Path, root: Path) -> str:
    try:
        return ey.posix_rel(p, root)
    except ValueError:
        return p.name


def matrix_csv(rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CSV_COLUMNS)
    for r in rows:
        w.writerow([r["id"], r["title"], r["source"], r["status"], ";".join(r["tests"]), ";".join(r["commits"]),
                    ";".join(r["files"])])
    return buf.getvalue()


def _short(items: list[str], n: int = 5, code: bool = True) -> str:
    shown = [f"`{x}`" if code else x for x in items[:n]]
    return ", ".join(shown) + (f" +{len(items) - n} more" if len(items) > n else "") if items else "—"


def matrix_md(rows: list[dict]) -> str:
    out = ["## Matrix", "", "| Story | Title | Status | Tests | Commits | Files |", "|---|---|---|---|---|---|"]
    for r in rows:
        title = r["title"].replace("|", "\\|")
        out.append(f"| {r['id']} | {title} | {r['status']} | {_short(r['tests'])} | {_short(r['commits'])} | "
                   f"{_short(r['files'])} |")
    if not rows:
        out.append("| — | No stories found | | | | |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG, formats=("md", "json"))
    ap.add_argument("--stories", metavar="DIR", help="requirements folder (default docs/sdlc/requirements)")
    ap.add_argument("--stories-csv", metavar="FILE", help="Jira CSV export with Issue key/Key and Summary columns")
    ap.add_argument("--id-pattern", metavar="REGEX", help="story ID regex (default: profile, else [A-Z]+-\\d+)")
    ap.add_argument("--since", metavar="TAG", help="only commits after this tag or ref (default: all history)")
    ap.add_argument("--csv", metavar="FILE", help="also write the matrix as CSV to FILE")
    args = ap.parse_args(argv)

    def go() -> int:
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        rx = id_regex(args.id_pattern or ey.profile_get(profile, "integrations.issue_key_pattern", DEFAULT_ID_PATTERN))

        # stories
        stories: list[dict] = []
        sdir = root / (args.stories or "docs/sdlc/requirements")
        if sdir.is_dir():
            for md in sorted(sdir.rglob("*.md")):
                stories += stories_from_markdown(ey.read_text(md), rel_or_name(md, root), rx)
        elif args.stories:
            raise ey.UsageError(f"--stories {args.stories!r} is not a directory")
        if args.stories_csv:
            cfile = root / args.stories_csv
            if not cfile.is_file():
                raise ey.UsageError(f"--stories-csv {args.stories_csv!r} not found")
            stories += stories_from_csv(cfile.read_text(encoding="utf-8-sig", errors="replace"),
                                        rel_or_name(cfile, root))
        if not stories:
            raise ey.UsageError(f"no story IDs found in {rel_or_name(sdir, root)}; pass --stories DIR or "
                                "--stories-csv FILE, or check --id-pattern")
        by_id: dict[str, dict] = {}
        for s in stories:
            by_id.setdefault(s["id"], s)

        # tests
        test_files = [r for r in ey.iter_files(root, args.include, args.exclude) if is_test_file(r)]
        tests_for: dict[str, list[str]] = {}
        findings = []
        for rel in test_files:
            for sid, line in test_refs(ey.read_text(root / rel), rx).items():
                if sid in by_id:
                    tests_for.setdefault(sid, []).append(rel)
                else:
                    findings.append(ey.finding(
                        f"EY-RTM-002:{rel}:{line}:{sid}", "EY-RTM-002", "low",
                        f"Test references {sid}, which is not a known story", rel, line,
                        recommendation="Fix the ID in the test, or add the story to the requirements.",
                        confidence="medium", story=sid))

        # commits
        in_git = git_state(root)
        if args.since and not in_git:
            raise ey.UsageError("--since needs a git repository at --path")
        if args.since:
            ey.git(["rev-parse", "--verify", "--quiet", f"{args.since}^{{commit}}"], root, timeout=30)
        commits = read_commits(root, args.since) if in_git else []
        commits_for: dict[str, list[dict]] = {}
        for c in commits:
            for sid in dict.fromkeys(m.group(0) for m in rx.finditer(c["message"])):
                if sid in by_id:
                    commits_for.setdefault(sid, []).append(c)

        rows = []
        for sid, s in by_id.items():
            tests = sorted(set(tests_for.get(sid, [])))
            cs = commits_for.get(sid, [])
            files = sorted({f for c in cs for f in c["files"]})
            rows.append({"id": sid, "title": s["title"], "source": f"{s['file']}:{s['line']}",
                         "status": "tested" if tests else "untested", "tests": tests,
                         "commits": [c["sha"][:12] for c in cs], "files": files})
            if not tests:
                findings.append(ey.finding(
                    f"EY-RTM-001:{sid}", "EY-RTM-001", "medium", f"Story {sid} has no linked tests", s["file"],
                    s["line"], recommendation=f'Tag the tests that cover it, e.g. @Tag("{sid}") or // {sid}.',
                    story=sid))
            if in_git and not cs:
                findings.append(ey.finding(
                    f"EY-RTM-003:{sid}", "EY-RTM-003", "low",
                    f"Story {sid} has no commits mentioning it" + (f" since {args.since}" if args.since else ""),
                    s["file"], s["line"], recommendation=f"Mention {sid} in the commit messages that implement it.",
                    confidence="medium", story=sid))

        with_tests = sum(1 for r in rows if r["tests"])
        summary = {"stories_total": len(rows), "with_tests": with_tests, "without_tests": len(rows) - with_tests,
                   "without_commits": sum(1 for r in rows if not r["commits"]) if in_git else None,
                   "test_files_scanned": len(test_files), "commits_scanned": len(commits), "git": in_git,
                   "since": args.since, "unknown_test_refs": sum(f["rule"] == "EY-RTM-002" for f in findings)}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, {"matrix": rows})
        scope = (f"{len(commits)} commits since {args.since}" if args.since else f"{len(commits)} commits") \
            if in_git else "no git repository, commits not linked"
        lines = [f"Stories: {len(rows)} total, {with_tests} with tests, {len(rows) - with_tests} without tests",
                 f"Scanned {len(test_files)} test files and {scope}",
                 f"Tests referencing unknown stories: {summary['unknown_test_refs']}",
                 "Full matrix below; use --csv or --save for traceability.csv"]
        md = ey.render_md(report, "Traceability matrix", lines) + "\n" + matrix_md(rows)
        table = matrix_csv(rows)
        if args.csv:
            out = Path(args.csv)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(table, encoding="utf-8")
            ey.log(args, f"wrote {out}")
        if args.save:
            dest = ey.reports_dir(root, profile) / TOOL
            dest.mkdir(parents=True, exist_ok=True)
            ey.inside_repo(root, dest / "traceability.csv", "report path").write_text(table, encoding="utf-8")
            ey.inside_repo(root, dest / "traceability.md", "report path").write_text(md, encoding="utf-8")
            ey.log(args, f"saved {dest / 'traceability.csv'} and traceability.md")
        return ey.emit(args, report, md, None, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
