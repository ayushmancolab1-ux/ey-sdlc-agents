#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Detect flaky tests from repeated or historical JUnit XML results.

Every <testcase> occurrence is one execution. Tests whose outcome flips between pass and fail across at
least --min-runs executions are flaky; failure rate, duration spread and the most common failure message
are reported. --rerun runs YOUR test command N times to produce the results (it executes that command).
"""
from __future__ import annotations

import glob
import os
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-flaky-test-detector", "1.0.0"
EPILOG = """examples:
  python3 scripts/flaky_tests.py --path . --results build/test-results/         # every *.xml below a folder
  python3 scripts/flaky_tests.py --path . --results "ci-artifacts/**/TEST-*.xml" --min-runs 5 --format json
  python3 scripts/flaky_tests.py --path . --rerun "pytest tests/api --junitxml={output_dir}/junit.xml" --times 10
  python3 scripts/flaky_tests.py --path . --rerun "mvn -q test -Dsurefire.reportsDirectory={output_dir}" --times 5

--rerun EXECUTES the given command N times (no shell; split with shlex), in --path, with a timeout per run
  and EY_RUN_INDEX=0..N-1 in its environment. {output_dir} is replaced by a fresh temporary folder per run;
  JUnit XML found there (and, with --results, files matching --results copied after each run) is analysed.
  Only pass commands you would run yourself.

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error (no results, bad flags), 3 rerun command not found
"""
CV_LIMIT, MIN_MEAN_S = 0.5, 0.1  # duration coefficient of variation; ignore very fast tests
FAIL_TAGS = ("failure", "error")
RERUN_TAGS = ("flakyFailure", "flakyError", "rerunFailure", "rerunError")  # Maven Surefire retries


# --------------------------------------------------------------------------
# Collect and parse
# --------------------------------------------------------------------------
def expand(patterns: list[str]) -> list[Path]:
    """Files from folders (every *.xml below), globs (** allowed) or plain paths."""
    out: set[Path] = set()
    for pat in patterns:
        p = Path(pat)
        if p.is_dir():
            out.update(x for x in p.rglob("*.xml") if x.is_file())
        elif p.is_file():
            out.add(p)
        else:
            out.update(Path(x) for x in glob.glob(pat, recursive=True) if Path(x).is_file())
    return sorted(out)


def _msg(el) -> str:
    text = (el.get("message") or el.text or el.get("type") or "").strip()
    return text.splitlines()[0][:200] if text else "(no message)"


def parse_junit(text: str) -> list[dict]:
    """Executions from one JUnit XML document: [{id, file, outcome, time, message}]."""
    root = ey.safe_xml_fromstring(text)
    if root.tag not in ("testsuites", "testsuite"):
        raise ValueError(f"not JUnit XML (root <{root.tag}>)")
    out = []
    for suite in root.iter("testsuite"):
        for tc in suite.findall("testcase"):
            cls = tc.get("classname") or suite.get("name") or ""
            tid = f"{cls}::{tc.get('name', '?')}" if cls else tc.get("name", "?")
            try:
                t = float(tc.get("time", "")) if tc.get("time") else None
            except ValueError:
                t = None
            base = {"id": tid, "file": tc.get("file"), "time": t}
            failed = next((c for c in tc if c.tag in FAIL_TAGS), None)
            if failed is not None:
                out.append({**base, "outcome": "fail", "message": _msg(failed)})
            elif tc.find("skipped") is not None:
                out.append({**base, "outcome": "skipped", "message": None})
            else:
                out.append({**base, "outcome": "pass", "message": None})
            for r in (c for c in tc if c.tag in RERUN_TAGS):
                rt = r.get("time")
                out.append({**base, "time": float(rt) if rt else None, "outcome": "fail", "message": _msg(r)})
    return out


def load(files: list[Path], args) -> tuple[list[dict], int, list[str]]:
    execs, bad = [], []
    for f in files:
        try:
            execs += parse_junit(ey.read_text(f))
        except (SyntaxError, ValueError) as e:  # ET.ParseError is a SyntaxError
            bad.append(f.as_posix())
            ey.log(args, f"skipped {f}: {e}")
    return execs, len(files) - len(bad), bad


# --------------------------------------------------------------------------
# Rerun (executes the user's command)
# --------------------------------------------------------------------------
def split_command(command: str, windows: bool = os.name == "nt") -> list[str]:
    """shlex.split; on Windows keep backslashes (non-POSIX mode) and drop the surrounding quotes."""
    if not windows:
        return shlex.split(command)
    return [t[1:-1] if len(t) > 1 and t[0] == t[-1] and t[0] in "\"'" else t for t in shlex.split(command, posix=False)]


def rerun(command: str, times: int, timeout: int, root: Path, copy_globs: list[str], work: Path, args) -> dict:
    tokens = split_command(command)
    if not tokens:
        raise ey.UsageError("--rerun command is empty")
    first = Path(tokens[0])
    exe = str(root / first) if len(first.parts) > 1 and (root / first).is_file() else shutil.which(tokens[0])
    if exe is None:
        raise ey.MissingDependency(f"rerun command '{tokens[0]}' was not found on PATH")
    codes, timeouts = [], 0
    for i in range(times):
        out_dir = work / f"run-{i}"
        out_dir.mkdir(parents=True)
        cmd = [exe, *(t.replace("{output_dir}", str(out_dir)) for t in tokens[1:])]
        ey.log(args, f"run {i + 1}/{times}: {shlex.join(tokens)}")
        try:
            r = subprocess.run(cmd, cwd=root, env={**os.environ, "EY_RUN_INDEX": str(i)}, capture_output=True,
                               timeout=timeout, check=False, shell=False)
            codes.append(r.returncode)
        except subprocess.TimeoutExpired:
            codes.append(None)
            timeouts += 1
        except OSError as e:  # e.g. a shebang script on Windows (WinError 193)
            raise ey.UsageError(f"cannot execute '{tokens[0]}': {e}. Run scripts through their interpreter, "
                                f"e.g. 'python {tokens[0]}'") from e
        for j, f in enumerate(expand(copy_globs)):
            shutil.copy2(f, out_dir / f"copied-{j}-{f.name}")
    return {"command": command, "times": times, "exit_codes": codes, "timeouts": timeouts}


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------
def _norm(msg: str) -> str:
    return re.sub(r"0x[0-9a-fA-F]+|\d+(\.\d+)?", "#", msg)


def analyse(execs: list[dict], min_runs: int):
    by_test: dict[str, list[dict]] = {}
    for e in execs:
        by_test.setdefault(e["id"], []).append(e)
    findings, rows, few = [], [], []
    for tid in sorted(by_test):
        ex = by_test[tid]
        ran = [e for e in ex if e["outcome"] != "skipped"]
        fails = [e for e in ran if e["outcome"] == "fail"]
        runs, nf = len(ran), len(fails)
        times = [e["time"] for e in ran if e["time"] is not None]
        mean = statistics.fmean(times) if times else None
        stdev = statistics.pstdev(times) if len(times) > 1 else (0.0 if times else None)
        cv = round(stdev / mean, 3) if mean else None
        top = None
        if fails:
            groups = Counter(_norm(e["message"]) for e in fails)
            key, count = groups.most_common(1)[0]
            top = {"message": next(e["message"] for e in fails if _norm(e["message"]) == key), "count": count}
        row = {"test": tid, "file": next((e["file"] for e in ex if e["file"]), None), "runs": runs, "passes": runs - nf,
               "failures": nf, "skipped": len(ex) - runs, "failure_rate": round(nf / runs, 3) if runs else 0.0,
               "duration_mean": round(mean, 3) if mean is not None else None,
               "duration_stdev": round(stdev, 3) if stdev is not None else None, "duration_cv": cv,
               "top_failure": top}
        flaky = 0 < nf < runs
        unstable = cv is not None and cv > CV_LIMIT and mean >= MIN_MEAN_S and len(times) >= min_runs
        if runs < min_runs:
            if flaky:
                few.append(tid)
            continue
        conf = "high" if runs >= 10 else "medium"
        timing = f"; duration mean {row['duration_mean']}s, CV {cv}" if mean is not None else ""
        if flaky:
            rate = row["failure_rate"]
            sev = "high" if rate >= 0.3 else "medium" if rate >= 0.1 else "low"
            findings.append(ey.finding(
                f"EY-FLK-001:{tid}", "EY-FLK-001", sev,
                f"Flaky: failed {nf} of {runs} runs ({round(rate * 100, 1)}%){timing}; "
                f"most common failure ({top['count']}x): {top['message']}", row["file"], None, None,
                "Quarantine or fix it: look for shared state, ordering, time, randomness, network or async waits "
                "(see references/flakiness-heuristics.md).", conf, test=tid))
        elif nf == runs:
            findings.append(ey.finding(
                f"EY-FLK-003:{tid}", "EY-FLK-003", "info",
                f"Failed in all {runs} runs (a consistent failure, not flakiness): {top['message']}",
                row["file"], None, None, "Treat it as a real defect (ey-defect-resolution).", conf, test=tid))
        if unstable:
            findings.append(ey.finding(
                f"EY-FLK-002:{tid}", "EY-FLK-002", "low",
                f"Unstable duration: mean {row['duration_mean']}s, stdev {row['duration_stdev']}s, CV {cv}",
                row["file"], None, None, "Check for timeouts, sleeps, external calls or resource contention.",
                conf, test=tid))
        if flaky or nf == runs or unstable:
            rows.append(row)
    rows.sort(key=lambda r: (r["failures"] == r["runs"], -r["failure_rate"], r["test"]))  # flaky first
    return findings, rows, few, len(by_test)


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG, formats=("md", "json"))
    ap.add_argument("--results", action="append", default=[], metavar="DIR_OR_GLOB",
                    help="JUnit XML folder, glob or file (repeatable); relative to the current directory")
    ap.add_argument("--min-runs", type=int, default=3, help="executions needed before judging a test (default 3)")
    ap.add_argument("--rerun", metavar="COMMAND", help="EXECUTES this test command --times times (see below)")
    ap.add_argument("--times", type=int, default=5, help="number of --rerun runs (default 5)")
    ap.add_argument("--timeout", type=int, default=1800, help="seconds allowed per --rerun run (default 1800)")
    args = ap.parse_args(argv)

    def go() -> int:
        if args.min_runs < 2:
            raise ey.UsageError("--min-runs must be at least 2")
        if not args.results and not args.rerun:
            raise ey.UsageError("give --results DIR_OR_GLOB, or --rerun COMMAND --times N")
        if args.rerun and not 1 <= args.times <= 100:
            raise ey.UsageError("--times must be between 1 and 100")
        if args.timeout < 1:
            raise ey.UsageError("--timeout must be positive")
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        reruns = None
        with tempfile.TemporaryDirectory(prefix="ey-flaky-") as tmp:
            if args.rerun:
                reruns = rerun(args.rerun, args.times, args.timeout, root, args.results, Path(tmp), args)
                files = expand([tmp])
            else:
                files = expand(args.results)
            if not files:
                raise ey.UsageError("no JUnit XML files found" + (" after the reruns (write them to {output_dir})"
                                                                  if args.rerun else f" in {args.results}"))
            execs, parsed, bad = load(files, args)
        findings, rows, few, ntests = analyse(execs, args.min_runs)
        count = Counter(f["rule"] for f in findings)
        summary = {"files_parsed": parsed, "files_skipped": len(bad), "tests": ntests, "executions": len(execs),
                   "min_runs": args.min_runs, "flaky": count["EY-FLK-001"], "consistently_failing": count["EY-FLK-003"],
                   "unstable_duration": count["EY-FLK-002"], "inconsistent_below_min_runs": len(few),
                   "reruns": reruns}
        artifacts = {"tests": rows, "inconsistent_below_min_runs": few, "skipped_files": bad}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts)
        lines = [f"Parsed {parsed} JUnit XML files: {ntests} tests, {len(execs)} executions"
                 + (f" from {args.times} reruns of `{args.rerun}`" if args.rerun else ""),
                 f"Flaky (min {args.min_runs} runs): {summary['flaky']}; consistently failing: "
                 f"{summary['consistently_failing']}; unstable duration: {summary['unstable_duration']}",
                 f"Inconsistent but too few runs to judge: {len(few)}"
                 + (f"; skipped unreadable files: {len(bad)}" if bad else ""),
                 "Per-test failure rate, duration mean/stdev/CV and top failure message are in artifacts.tests (JSON)"]
        md = ey.render_md(report, "Flaky test report", lines, columns=("severity", "rule", "test", "message"))
        return ey.emit(args, report, md, None, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
