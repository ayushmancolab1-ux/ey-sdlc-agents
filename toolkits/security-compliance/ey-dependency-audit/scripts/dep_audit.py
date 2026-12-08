#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Inventory third-party dependencies and check them against the OSV.dev vulnerability database.

Reads lockfiles and manifests (npm, yarn, pnpm, pip/poetry, Maven, Gradle, NuGet, Go). This is the only
toolkit script that uses the network: it POSTs package versions to https://api.osv.dev (HTTPS_PROXY is
honoured). Use --offline for an inventory and unpinned-version check with no network access.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402
import _ey_parsers as parsers  # noqa: E402

TOOL, VERSION = "ey-dependency-audit", "1.0.0"
EPILOG = """examples:
  python3 scripts/dep_audit.py --path .                         # markdown summary (queries OSV.dev)
  python3 scripts/dep_audit.py --path . --format json           # full findings + inventory
  python3 scripts/dep_audit.py --path . --offline --format json # inventory only, no network
  python3 scripts/dep_audit.py --path . --cache-dir .ey-agents/cache/osv --fail-on high
  python3 scripts/dep_audit.py --path . --format sarif --output deps.sarif

network: this is the only toolkit script that uses the network (https://api.osv.dev, 30 s timeout).
  It sends package names and versions only, never source code. HTTPS_PROXY / NO_PROXY are honoured.
  Use --offline when the network is not allowed.

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error or network error (retry with --offline)
"""

OSV_BATCH = "https://api.osv.dev/v1/querybatch"
OSV_VULN = "https://api.osv.dev/v1/vulns/"
TIMEOUT, BATCH, CACHE_TTL = 30, 1000, 24 * 3600
RULES = {
    "EY-DEP-001": "Dependency version has a known vulnerability (OSV.dev)",
    "EY-DEP-002": "Dependency uses a version range, not an exact version",
    "EY-DEP-003": "Dependency has no version",
}
DB_SEVERITY = {"critical": "critical", "high": "high", "moderate": "medium", "medium": "medium", "low": "low"}


class NetworkError(Exception):
    """OSV.dev could not be reached or returned an unusable response."""


# ---------------- network (the only place that touches it) ----------------
def http_json(method: str, url: str, body: dict | None = None, timeout: int = TIMEOUT) -> dict:
    """One HTTP call returning parsed JSON. urllib honours HTTPS_PROXY/NO_PROXY. Tests monkeypatch this."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,  # noqa: S310 - fixed https OSV endpoints
                                 headers={"Content-Type": "application/json", "User-Agent": f"{TOOL}/{VERSION}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - https OSV only  # nosec B310
            return json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise NetworkError(str(getattr(e, "reason", e))) from e


def osv(method: str, url: str, body: dict | None, cache_dir: Path | None) -> dict:
    """http_json with an optional 24-hour file cache keyed by the SHA-256 of the request."""
    key = hashlib.sha256(f"{method} {url}\n{json.dumps(body, sort_keys=True)}".encode()).hexdigest()
    p = cache_dir / f"{key}.json" if cache_dir else None
    if p and p.is_file() and time.time() - p.stat().st_mtime < CACHE_TTL:
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            pass  # corrupt cache entry: refetch
    data = http_json(method, url, body)
    if p:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data), encoding="utf-8")
    return data


# ---------------- severity ----------------
_AV = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}
_AC = {"L": 0.77, "H": 0.44}
_UI = {"N": 0.85, "R": 0.62}
_CIA = {"H": 0.56, "L": 0.22, "N": 0.0}


def _roundup(x: float) -> float:
    i = round(x * 100000)
    return i / 100000.0 if i % 10000 == 0 else (math.floor(i / 10000) + 1) / 10.0


def cvss3_score(vector: str) -> float | None:
    """CVSS v3.x base score from a vector string (None when the vector is not v3 or is incomplete)."""
    if not vector.startswith("CVSS:3."):
        return None
    m = dict(p.split(":", 1) for p in vector.split("/")[1:] if ":" in p)
    try:
        changed = m["S"] == "C"
        pr = {"N": 0.85, "L": 0.68 if changed else 0.62, "H": 0.5 if changed else 0.27}[m["PR"]]
        expl = 8.22 * _AV[m["AV"]] * _AC[m["AC"]] * pr * _UI[m["UI"]]
        iss = 1 - (1 - _CIA[m["C"]]) * (1 - _CIA[m["I"]]) * (1 - _CIA[m["A"]])
    except KeyError:
        return None
    impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15 if changed else 6.42 * iss
    if impact <= 0:
        return 0.0
    return _roundup(min((1.08 if changed else 1) * (impact + expl), 10))


def bucket(score: float) -> str:
    return "critical" if score >= 9 else "high" if score >= 7 else "medium" if score >= 4 else "low"


def severity_of(vuln: dict) -> tuple[str, float | None, str]:
    """(severity, CVSS score or None, confidence). CVSS v3 first, then database_specific.severity."""
    entries = list(vuln.get("severity") or [])
    for a in vuln.get("affected") or []:
        entries += a.get("severity") or []
    for s in entries:
        raw = str(s.get("score", ""))
        try:
            score = float(raw)
        except ValueError:
            score = cvss3_score(raw)
        if score is not None:
            return bucket(score), score, "high"
    for d in [vuln.get("database_specific") or {}] + [a.get("database_specific") or {}
                                                       for a in vuln.get("affected") or []]:
        sev = DB_SEVERITY.get(str(d.get("severity") or "").lower())
        if sev:
            return sev, None, "high"
    # shortcut: CVSS v2/v4 vectors are not scored; unknown severity is reported as medium, low confidence
    return "medium", None, "low"


def affected_for(vuln: dict, comp: dict) -> tuple[list[str], list[str]]:
    """(affected range strings, fixed versions) for this component's package."""
    def same(a: dict) -> bool:
        pkg = a.get("package") or {}
        return pkg.get("ecosystem") == comp["ecosystem"] and str(pkg.get("name", "")).lower() == comp["name"].lower()

    entries = [a for a in vuln.get("affected") or [] if same(a)] or list(vuln.get("affected") or [])
    ranges, fixed = [], set()
    for a in entries:
        for r in a.get("ranges") or []:
            intro = None
            for ev in r.get("events") or []:
                if "introduced" in ev:
                    intro = ev["introduced"]
                for k in ("fixed", "last_affected"):
                    if k in ev:
                        ranges.append(f">={intro or '0'}, {'<' if k == 'fixed' else '<='}{ev[k]}")
                        if k == "fixed":
                            fixed.add(ev[k])
                        intro = None
            if intro is not None:
                ranges.append(f">={intro}")
    return sorted(set(ranges)), sorted(fixed)


# ---------------- audit ----------------
def query_version(c: dict) -> str:
    return c["version"].lstrip("v") if c["ecosystem"] == "Go" else c["version"]


def query_osv(comps: list[dict], cache_dir: Path | None) -> dict[int, list[str]]:
    """Index of comps -> advisory IDs, using OSV querybatch in batches of BATCH."""
    hits: dict[int, list[str]] = {}
    for start in range(0, len(comps), BATCH):
        chunk = comps[start:start + BATCH]
        body = {"queries": [{"package": {"name": c["name"], "ecosystem": c["ecosystem"]}, "version": query_version(c)}
                            for c in chunk]}
        results = osv("POST", OSV_BATCH, body, cache_dir).get("results")
        if not isinstance(results, list) or len(results) != len(chunk):
            raise NetworkError("unexpected querybatch response from OSV.dev")
        # shortcut: next_page_token (>1000 advisories for one package) is not followed; none seen in practice
        for i, res in enumerate(results):
            ids = sorted({v["id"] for v in (res or {}).get("vulns") or [] if v.get("id")})
            if ids:
                hits[start + i] = ids
    return hits


def vuln_finding(c: dict, vuln: dict) -> dict:
    vid = vuln.get("id", "unknown")
    sev, score, conf = severity_of(vuln)
    aliases = sorted(a for a in vuln.get("aliases") or [] if a.startswith(("CVE-", "GHSA-")))
    ranges, fixed = affected_for(vuln, c)
    label = vid + (f" ({', '.join(aliases)})" if aliases else "")
    text = vuln.get("summary") or (vuln.get("details") or "").split("\n", 1)[0][:160] or "known vulnerability"
    rec = (f"Upgrade {c['name']} to a fixed version: {', '.join(fixed)}." if fixed else
           "No fixed version is published; consider an alternative package or a documented mitigation.")
    return ey.finding(f"{vid}:{c['purl']}", "EY-DEP-001", sev, f"{c['name']}@{c['version']} is affected by {label}: "
                      f"{text}", c["source"], recommendation=rec, confidence=conf, package=c["name"],
                      ecosystem=c["ecosystem"], installed_version=c["version"], advisory=vid, aliases=aliases,
                      cvss_score=score, affected=ranges, fixed_versions=fixed, scope=c["scope"], direct=c["direct"],
                      url=f"https://osv.dev/vulnerability/{vid}")


def pin_findings(comps: list[dict]) -> list[dict]:
    out = []
    for c in comps:
        if c["pinned"]:
            continue
        if c["version"]:
            out.append(ey.finding(f"EY-DEP-002:{c['source']}:{c['name']}", "EY-DEP-002", "low",
                                  f"{c['name']} uses the version range '{c['version']}', so builds are not "
                                  "reproducible and it cannot be checked against OSV exactly", c["source"],
                                  recommendation="Commit a lockfile or pin an exact version.", package=c["name"],
                                  ecosystem=c["ecosystem"], installed_version=c["version"]))
        else:
            out.append(ey.finding(f"EY-DEP-003:{c['source']}:{c['name']}", "EY-DEP-003", "low",
                                  f"{c['name']} has no version, so it cannot be checked against OSV", c["source"],
                                  recommendation="Declare an exact version (or manage it in a lockfile/BOM).",
                                  package=c["name"], ecosystem=c["ecosystem"], installed_version=None))
    return out


def audit(comps: list[dict], cache_dir: Path | None) -> tuple[list[dict], int]:
    """Vulnerability findings and the number of advisories fetched."""
    pinned = [c for c in comps if c["pinned"]]
    hits = query_osv(pinned, cache_dir)
    details: dict[str, dict] = {}
    for vid in sorted({v for ids in hits.values() for v in ids}):
        details[vid] = osv("GET", OSV_VULN + urllib.parse.quote(vid, safe=""), None, cache_dir)
    findings = [vuln_finding(pinned[i], details[vid]) for i, ids in sorted(hits.items()) for vid in ids]
    return findings, len(details)


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG)
    ap.add_argument("--offline", action="store_true", help="no network: inventory and pinning checks only")
    ap.add_argument("--cache-dir", metavar="DIR", help="cache OSV responses here for 24 hours")
    args = ap.parse_args(argv)

    def go() -> int:
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        files = ey.iter_files(root, args.include, args.exclude, skip_generated=False)  # lockfiles look generated
        comps, manifests, errors = parsers.collect_components(root, files)
        findings = pin_findings(comps)
        advisories = 0
        if not args.offline and any(c["pinned"] for c in comps):
            ey.log(args, f"querying OSV.dev for {sum(c['pinned'] for c in comps)} packages")
            try:
                vulns, advisories = audit(comps, Path(args.cache_dir) if args.cache_dir else None)
            except NetworkError as e:
                raise ey.UsageError(f"could not reach OSV.dev ({e}). Check HTTPS_PROXY, or re-run with --offline "
                                    "for an inventory without vulnerability data.") from e
            findings += vulns
        by_sev = Counter(f["severity"] for f in findings)
        vulnerable = {(f["ecosystem"], f["package"], f["installed_version"]) for f in findings
                      if f["rule"] == "EY-DEP-001"}
        summary = {"components": len(comps), "pinned": sum(c["pinned"] for c in comps),
                   "by_ecosystem": dict(sorted(Counter(c["ecosystem"] for c in comps).items())),
                   "manifests": manifests, "parse_errors": errors, "offline": args.offline,
                   "vulnerable_components": len(vulnerable), "advisories": advisories, "findings": len(findings),
                   "by_severity": {s: by_sev.get(s, 0) for s in reversed(ey.SEVERITIES)}}
        inventory = [{k: c[k] for k in ("ecosystem", "name", "version", "scope", "direct", "pinned", "purl",
                                         "license", "source")} for c in comps]
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, {"inventory": inventory})
        sev_text = ", ".join(f"{k} {v}" for k, v in summary["by_severity"].items() if v) or "none"
        lines = [f"{len(comps)} components from {len(manifests)} manifests/lockfiles "
                 f"({', '.join(f'{k} {v}' for k, v in summary['by_ecosystem'].items()) or 'none found'})",
                 ("Offline mode: inventory and pinning checks only, no vulnerability data" if args.offline else
                  f"OSV.dev: {len(vulnerable)} vulnerable components, {advisories} advisories"),
                 f"Findings: {len(findings)} ({sev_text})"]
        if errors:
            lines.append(f"Could not parse: {', '.join(errors)}")
        md = ey.render_md(report, "Dependency audit", lines)
        return ey.emit(args, report, md, RULES, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
