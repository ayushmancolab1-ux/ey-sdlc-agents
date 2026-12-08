#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Scan a repository (and optionally recent git history) for hardcoded secrets.

Pattern rules plus an entropy check for generic assignments. Output never contains a full
secret: only the first 4 characters and a SHA-256 fingerprint (use it to allowlist).
"""
from __future__ import annotations

import fnmatch
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-secrets-scan", "1.0.0"
EPILOG = """examples:
  python3 scripts/secrets_scan.py --path .                      # markdown summary
  python3 scripts/secrets_scan.py --path . --format json        # full findings
  python3 scripts/secrets_scan.py --path . --format sarif --output secrets.sarif
  python3 scripts/secrets_scan.py --path . --history 50 --fail-on high

allowlist: .ey-agents/secrets-allowlist.yaml
  paths: ["test/fixtures/**"]      # path globs to skip
  rules: ["EY-SEC-010"]            # rule IDs to skip
  fingerprints: ["<sha256>"]       # specific values (fingerprint from the JSON output)

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error, 3 git missing (with --history)
"""

# (id, title, severity, confidence, regex, secret group)
RULES = [
    ("EY-SEC-001", "AWS access key ID", "high", "high", r"\b((?:AKIA|ASIA)[0-9A-Z]{16})\b", 1),
    ("EY-SEC-002", "AWS secret access key", "critical", "medium",
     r"(?i)aws.{0,20}(?:secret|private).{0,20}?['\"=:\s]+([A-Za-z0-9/+]{40})(?![A-Za-z0-9/+])", 1),
    ("EY-SEC-003", "Azure storage account key or connection string", "critical", "high",
     r"AccountKey=([A-Za-z0-9+/]{86}==)", 1),
    ("EY-SEC-004", "GCP service-account private key", "critical", "high",
     r"\"private_key_id\"\s*:\s*\"([a-f0-9]{40})\"", 1),
    ("EY-SEC-005", "GitHub token", "high", "high",
     r"\b((?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{60,})\b", 1),
    ("EY-SEC-006", "GitLab personal access token", "high", "high", r"\b(glpat-[A-Za-z0-9_-]{20,})\b", 1),
    ("EY-SEC-007", "Slack token", "high", "high", r"\b(xox[baprs]-[A-Za-z0-9-]{10,})", 1),
    ("EY-SEC-008", "Stripe live key", "critical", "high", r"\b([sr]k_live_[A-Za-z0-9]{20,})\b", 1),
    ("EY-SEC-009", "JSON Web Token", "medium", "medium",
     r"\b(eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})", 1),
    ("EY-SEC-010", "Private key (PEM)", "critical", "high",
     r"(-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----)", 1),
    ("EY-SEC-011", "Credentials in a connection URL", "high", "high",
     r"(?i)\b(?:jdbc:)?[a-z][a-z0-9+.-]*://[^\s/:@'\"]+:([^\s@'\"/]{3,})@[^\s'\"]+", 1),
    ("EY-SEC-012", "Password in a JDBC/ODBC connection string", "high", "high",
     r"(?i)(?:jdbc:|odbc|driver=|server=)[^\n'\"]*?(?:password|pwd)=([^;&\s'\"]{3,})", 1),
    ("EY-SEC-013", "Salesforce session ID", "critical", "high", r"\b(00D[A-Za-z0-9]{12,15}![A-Za-z0-9._]{40,})", 1),
    ("EY-SEC-014", "Generic secret assignment (high entropy)", "medium", "medium",
     r"(?i)\b(?:password|passwd|pwd|secret|client[_-]?secret|api[_-]?key|access[_-]?token|auth[_-]?token|token)"
     r"\b[\"']?\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']", 1),
]
COMPILED = [(rid, title, sev, conf, re.compile(rx), grp) for rid, title, sev, conf, rx, grp in RULES]
SARIF_RULES = {rid: title for rid, title, *_ in RULES}
PLACEHOLDER = re.compile(r"(?i)^(\$\{.*\}|<.*>|%\(.*\)s|\{\{.*\}\}|x+|\*+|changeme|change_me|password|secret|"
                         r"example.*|dummy.*|your[_-].*|placeholder.*|redacted.*|test.*|fake.*|sample.*|none|null)$")
VARIABLE_VALUE_RULES = {"EY-SEC-011", "EY-SEC-012"}  # values that are often ${VAR} references
MAX_BYTES = 2_000_000
RECOMMEND = ("Rotate or revoke this credential first; removing it from code is not enough once it is in git "
             "history. Then move it to a secret store or environment variable and purge history if required.")


def entropy(s: str) -> float:
    """Shannon entropy in bits per character."""
    if not s:
        return 0.0
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def load_allowlist(root: Path) -> dict:
    p = root / ".ey-agents" / "secrets-allowlist.yaml"
    if not p.is_file():
        return {"paths": [], "rules": [], "fingerprints": []}
    try:
        data = ey.load_yaml(ey.read_text(p)) or {}
    except ey.YamlError as e:
        raise ey.UsageError(f"invalid allowlist {p}: {e}") from e
    return {k: list(data.get(k) or []) for k in ("paths", "rules", "fingerprints")}


def scan_text(text: str, rel: str, min_entropy: float, commit: str | None = None,
              line_map: list[int] | None = None) -> list[dict]:
    """Findings for one file's text. line_map maps text lines to source lines (history mode)."""
    out = []
    lines = text.splitlines()
    for idx, line in enumerate(lines, 1):
        if len(line) > 5000:
            continue
        for rid, title, sev, conf, rx, grp in COMPILED:
            for m in rx.finditer(line):
                value = m.group(grp)
                if rid == "EY-SEC-014" and (PLACEHOLDER.match(value) or entropy(value) < min_entropy):
                    continue
                if rid in VARIABLE_VALUE_RULES and PLACEHOLDER.match(value):
                    continue
                fp = ey.fingerprint(value)
                src_line = line_map[idx - 1] if line_map else idx
                extra = {"match": ey.redact(value), "fingerprint": fp}
                if commit:
                    extra["commit"] = commit
                out.append(ey.finding(f"{rid}:{rel}:{src_line}:{fp[:8]}", rid, sev, f"{title} found", rel,
                                      src_line, recommendation=RECOMMEND, confidence=conf, **extra))
    # one value, one finding: drop generic matches that a specific rule already reported
    specific = {(f["file"], f["line"], f["fingerprint"]) for f in out if f["rule"] != "EY-SEC-014"}
    return [f for f in out if f["rule"] != "EY-SEC-014" or (f["file"], f["line"], f["fingerprint"]) not in specific]


def is_binary(data: bytes) -> bool:
    return b"\0" in data[:8000]


def scan_tree(root: Path, files: list[str], min_entropy: float) -> tuple[list[dict], int]:
    findings, scanned = [], 0
    for rel in files:
        p = root / rel
        try:
            if p.stat().st_size > MAX_BYTES:
                continue
            data = p.read_bytes()
        except OSError:
            continue
        if is_binary(data):
            continue
        scanned += 1
        findings += scan_text(data.decode("utf-8", "replace"), rel, min_entropy)
    return findings, scanned


def scan_history(root: Path, n: int, min_entropy: float) -> list[dict]:
    """Scan lines added in the last n commits (`git log -p`)."""
    if not ey.has_git_repo(root):
        raise ey.UsageError("--history needs a git repository at --path")
    log = ey.git(["log", "-p", f"-n{n}", "--no-color", "--unified=0", "--format=commit %H"], root, timeout=600)
    findings, commit, path, new_line = [], None, None, 0
    for raw in log.splitlines():
        if raw.startswith("commit "):
            commit = raw.split()[1]
        elif raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else None
        elif raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            new_line = int(m.group(1)) if m else 0
        elif raw.startswith("+") and path:
            findings += scan_text(raw[1:], path, min_entropy, commit=commit[:12] if commit else None,
                                  line_map=[new_line])
            new_line += 1
    return findings


def apply_allowlist(findings: list[dict], allow: dict) -> tuple[list[dict], int]:
    kept = [f for f in findings
            if f["rule"] not in allow["rules"]
            and f["fingerprint"] not in allow["fingerprints"]
            and not any(fnmatch.fnmatch(f["file"] or "", g) for g in allow["paths"])]
    return kept, len(findings) - len(kept)


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG)
    ap.add_argument("--history", type=int, default=0, metavar="N", help="also scan lines added in the last N commits")
    ap.add_argument("--min-entropy", type=float, default=3.5,
                    help="entropy threshold (bits/char) for generic assignments (default 3.5)")
    args = ap.parse_args(argv)

    def go() -> int:
        if args.history < 0:
            raise ey.UsageError("--history must be >= 0")
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        allow = load_allowlist(root)
        files = ey.iter_files(root, args.include, args.exclude, skip_generated=False)
        files = [f for f in files if not f.startswith(".ey-agents/")]
        findings, scanned = scan_tree(root, files, args.min_entropy)
        if args.history:
            findings += scan_history(root, args.history, args.min_entropy)
        findings, suppressed = apply_allowlist(findings, allow)
        by_sev = Counter(f["severity"] for f in findings)
        summary = {"files_scanned": scanned, "findings": len(findings), "suppressed": suppressed,
                   "history_commits": args.history,
                   "by_severity": {s: by_sev.get(s, 0) for s in reversed(ey.SEVERITIES)}}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings)
        sev_text = ", ".join(f"{k} {v}" for k, v in summary["by_severity"].items() if v)
        lines = [f"Scanned {scanned} files" + (f" and the last {args.history} commits" if args.history else ""),
                 f"Findings: {len(findings)} ({sev_text or 'none'}); suppressed by allowlist: {suppressed}",
                 "Values are redacted to 4 characters; use the fingerprint to allowlist false positives",
                 "True positives: rotate the credential first, then remove it from code and history"]
        md = ey.render_md(report, "Secrets scan", lines, columns=("severity", "rule", "location", "message", "match"))
        return ey.emit(args, report, md, SARIF_RULES, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
