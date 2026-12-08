#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Run a check-only (validation) deployment of Salesforce DX metadata with the sf CLI and summarise it.

First confirms the target org is a sandbox or scratch org (`sf org display --json`), then runs
`sf project deploy validate --json` and reports component errors, Apex test failures and code coverage.
It never performs a real deployment, and access tokens and session IDs are scrubbed from all output.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-sf-deploy-validate", "1.0.0"
EPILOG = """examples:
  python3 scripts/sf_validate.py --path . --target-org qa-sandbox --manifest manifest/package.xml
  python3 scripts/sf_validate.py --path . --target-org qa-sandbox --source-dir force-app --format json
  python3 scripts/sf_validate.py --path . --target-org qa-sandbox --manifest manifest/package.xml \\
      --test-level RunSpecifiedTests --tests AccountServiceTest,OrderServiceTest --wait 60

safety:
  The org must be confirmed as a sandbox or scratch org (isSandbox / isScratch / sandbox or scratch
  instance URL). Otherwise the script stops with exit 2. --confirm-org-is-not-production overrides
  that check; only pass it when the user has explicitly confirmed the org is not production.
  The script only runs `sf org display` and `sf project deploy validate` (check-only).

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error or org not confirmed as non-production, 3 sf missing
"""
TEST_LEVELS = ["RunSpecifiedTests", "RunLocalTests", "NoTestRun"]
MIN_COVERAGE = 75.0
SECRET_KEYS = {"accesstoken", "sessionid", "refreshtoken", "clientsecret", "password", "authcode", "sfdxauthurl",
               "privatekey", "token"}
SESSION_RE = re.compile(r"\b00D[A-Za-z0-9]{12,15}![A-Za-z0-9._]{20,}")
RULES = [  # (id, title, severity)
    ("EY-SFVAL-001", "Component failed validation", "high"),
    ("EY-SFVAL-002", "Apex test failed", "high"),
    ("EY-SFVAL-003", "Apex code coverage below 75%", "medium"),
    ("EY-SFVAL-004", "Code coverage warning", "medium"),
    ("EY-SFVAL-005", "Validation failed", "high"),
    ("EY-SFVAL-006", "Org not confirmed as sandbox or scratch; validated on user confirmation", "info"),
]
RULE = {r[0]: r for r in RULES}
RECOMMEND = {
    "EY-SFVAL-001": "Fix the component error at the reported file and line, then validate again.",
    "EY-SFVAL-002": "Run the failing test locally or in the sandbox, fix the code or test data, then validate again.",
    "EY-SFVAL-003": "Add or extend tests for this class or trigger; each needs at least 75% for production.",
    "EY-SFVAL-004": "Raise coverage for the named component or the org average before a production release.",
    "EY-SFVAL-005": "Read the sf error message; check the org alias, the manifest or source path and the API version.",
    "EY-SFVAL-006": "Double-check the org before reusing this validation; production deploys are done by a human.",
}


def scrub(obj):
    """Copy of obj with token-like keys redacted and session-ID-shaped strings masked, recursively."""
    if isinstance(obj, dict):
        return {k: "[redacted]" if re.sub(r"[^a-z]", "", str(k).lower()) in SECRET_KEYS else scrub(v)
                for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v) for v in obj]
    if isinstance(obj, str):
        return SESSION_RE.sub("[redacted session id]", obj)
    return obj


def as_list(v) -> list:
    """The Metadata API returns a single object instead of a one-item list."""
    return v if isinstance(v, list) else ([] if v is None else [v])


def sf_json(cmd: list[str], timeout: int) -> dict:
    r = ey.run(["sf", *cmd, "--json"], timeout=timeout)
    try:
        doc = json.loads(r.stdout)
    except json.JSONDecodeError as e:
        msg = scrub((r.stderr or r.stdout or "").strip())[:300]
        raise ey.UsageError(f"`sf {' '.join(cmd[:3])}` did not return JSON (exit {r.returncode}): {msg}") from e
    return scrub(doc) if isinstance(doc, dict) else {}


def org_kind(res: dict) -> str:
    """'sandbox', 'scratch' or 'unconfirmed' from `sf org display` result fields."""
    if res.get("isScratch") is True or res.get("isScratchOrg") is True or res.get("devHubId"):
        return "scratch"
    if res.get("isSandbox") is True:
        return "sandbox"
    host = urlparse(str(res.get("instanceUrl") or "")).hostname or ""
    if host.endswith(".scratch.my.salesforce.com"):
        return "scratch"
    if host.endswith(".sandbox.my.salesforce.com"):
        return "sandbox"
    return "unconfirmed"


def _f(rid: str, detail: str, file: str | None = None, line: int | None = None, key: str = "", **extra) -> dict:
    _, title, sev = RULE[rid]
    return ey.finding(f"{rid}:{key or detail[:80]}", rid, sev, f"{title}: {detail}", file, line,
                      recommendation=RECOMMEND[rid], confidence="high", **extra)


def _int(v) -> int | None:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def parse_validate(doc: dict) -> tuple[list[dict], dict]:
    """Findings and summary fields from `sf project deploy validate --json` (success or error shape)."""
    res = doc.get("result") or doc.get("data") or {}
    res = res if isinstance(res, dict) else {}
    details = res.get("details") or {}
    rtr = details.get("runTestResult") or {}
    findings = []
    for c in as_list(details.get("componentFailures")):
        warn = str(c.get("problemType", "")).lower() == "warning"
        f = _f("EY-SFVAL-001", f"{c.get('componentType')} {c.get('fullName')}: {c.get('problem')}",
               c.get("fileName") or None, _int(c.get("lineNumber")),
               key=f"{c.get('componentType')}:{c.get('fullName')}:{c.get('lineNumber')}")
        if warn:
            f["severity"] = "low"
        findings.append(f)
    for t in as_list(rtr.get("failures")):
        name = f"{t.get('name')}.{t.get('methodName')}"
        findings.append(_f("EY-SFVAL-002", f"{name}: {t.get('message')}", key=name,
                           stack_trace=t.get("stackTrace")))
    covered = total = 0
    coverage = []
    for c in as_list(rtr.get("codeCoverage")):
        n, miss = _int(c.get("numLocations")) or 0, int(c.get("numLocationsNotCovered") or 0)
        if not n:
            continue
        pct = round(100.0 * (n - miss) / n, 1)
        covered, total = covered + n - miss, total + n
        coverage.append({"name": c.get("name"), "type": c.get("type"), "percent": pct})
        if pct < MIN_COVERAGE:
            findings.append(_f("EY-SFVAL-003", f"{c.get('type') or 'Class'} {c.get('name')} is {pct}%",
                               key=str(c.get("name"))))
    for w in as_list(rtr.get("codeCoverageWarnings")):
        findings.append(_f("EY-SFVAL-004", str(w.get("message")), key=str(w.get("name") or w.get("message"))))
    success = res.get("success") is True and doc.get("status", 0) == 0
    if not success and not findings:
        findings.append(_f("EY-SFVAL-005", str(doc.get("message") or res.get("errorMessage") or res.get("status")
                                               or "unknown error"), key=str(doc.get("name") or "error")))
    summary = {
        "success": success, "status": res.get("status") or doc.get("name"), "validation_id": res.get("id"),
        "components_deployed": res.get("numberComponentsDeployed"),
        "component_errors": res.get("numberComponentErrors"),
        "tests_run": res.get("numberTestsCompleted", rtr.get("numTestsRun")),
        "test_failures": res.get("numberTestErrors", rtr.get("numFailures")),
        "coverage_percent": round(100.0 * covered / total, 1) if total else None,
        "classes_below_75": sum(1 for c in coverage if c["percent"] < MIN_COVERAGE),
    }
    return findings, {"summary": summary, "coverage": sorted(coverage, key=lambda c: (c["percent"], str(c["name"])))}


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG, formats=("md", "json"))
    ap.add_argument("--target-org", required=True, metavar="ALIAS", help="org alias or username (ask the user)")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--manifest", metavar="package.xml", help="manifest to validate (relative to --path)")
    src.add_argument("--source-dir", metavar="DIR", help="source folder to validate (relative to --path)")
    ap.add_argument("--test-level", choices=TEST_LEVELS, default="RunLocalTests", help="default: RunLocalTests")
    ap.add_argument("--tests", metavar="A,B", help="comma-separated Apex test classes (RunSpecifiedTests)")
    ap.add_argument("--wait", type=int, default=30, metavar="MINUTES", help="minutes to wait (default 30)")
    ap.add_argument("--confirm-org-is-not-production", action="store_true",
                    help="the user confirmed the org is not production (only when it can't be detected)")
    args = ap.parse_args(argv)

    def go() -> int:
        tests = [t.strip() for t in (args.tests or "").split(",") if t.strip()]
        if args.test_level == "RunSpecifiedTests" and not tests:
            raise ey.UsageError("--test-level RunSpecifiedTests needs --tests A,B")
        if tests and args.test_level != "RunSpecifiedTests":
            raise ey.UsageError("--tests is only used with --test-level RunSpecifiedTests")
        if args.wait < 1:
            raise ey.UsageError("--wait must be at least 1 minute")
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        source = args.manifest or args.source_dir
        if not (root / source).exists():
            flag = "--manifest" if args.manifest else "--source-dir"
            raise ey.UsageError(f"{flag} {source!r} not found under --path")

        org_doc = sf_json(["org", "display", "--target-org", args.target_org], timeout=120)
        org = org_doc.get("result") if isinstance(org_doc.get("result"), dict) else None
        if org_doc.get("status", 0) != 0 or org is None:
            raise ey.UsageError(f"cannot read org {args.target_org!r}: {org_doc.get('message') or 'no result'}")
        kind = org_kind(org)
        if kind == "unconfirmed" and not args.confirm_org_is_not_production:
            raise ey.UsageError(f"org {args.target_org!r} could not be confirmed as a sandbox or scratch org. "
                                "Ask the user to confirm it is not production, then re-run with "
                                "--confirm-org-is-not-production.")
        ey.log(args, f"validating against {kind} org {args.target_org!r} (check-only)")

        cmd = ["project", "deploy", "validate", "--target-org", args.target_org,
               "--manifest" if args.manifest else "--source-dir", source, "--test-level", args.test_level,
               "--wait", str(args.wait)]
        for t in tests:
            cmd += ["--tests", t]
        doc = sf_json(cmd, timeout=args.wait * 60 + 120)
        findings, parsed = parse_validate(doc)
        if kind == "unconfirmed":
            findings.append(_f("EY-SFVAL-006", args.target_org, key=args.target_org))
        by_sev = Counter(f["severity"] for f in findings)
        summary = {"org": {"alias": args.target_org, "username": org.get("username"), "org_id": org.get("id"),
                           "instance_url": org.get("instanceUrl"), "kind": kind,
                           "confirmed_by_user": kind == "unconfirmed"},
                   "source": {"manifest": args.manifest, "source_dir": args.source_dir},
                   "test_level": args.test_level, "tests": tests, **parsed["summary"],
                   "by_severity": {k: by_sev.get(k, 0) for k in reversed(ey.SEVERITIES)}}
        artifacts = {"coverage": parsed["coverage"], "command": ["sf", *cmd, "--json"]}
        report = scrub(ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts))
        s = report["summary"]
        cov = f"{s['coverage_percent']}%" if s["coverage_percent"] is not None else "not reported"
        lines = [f"Check-only validation against {kind} org `{args.target_org}`: "
                 f"{'SUCCEEDED' if s['success'] else 'FAILED'} ({s['status']})",
                 f"Components deployed: {s['components_deployed']}, component errors: {s['component_errors']}",
                 f"Tests ({args.test_level}): {s['tests_run']} run, {s['test_failures']} failed; coverage {cov}, "
                 f"{s['classes_below_75']} classes below 75%",
                 "No real deployment was performed; a human runs the production deployment"]
        md = ey.render_md(report, "Salesforce deploy validation", lines)
        return ey.emit(args, report, md, None, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
