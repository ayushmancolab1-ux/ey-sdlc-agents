"""Shared helpers for EY SDLC toolkit scripts and build tools.

AUTHORED in shared/python/ and VENDORED into every toolkit skill's scripts/
folder by tools/sync.py. Edit only the shared copy.
Standard library only (Python 3.10+).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# YAML subset parser
# --------------------------------------------------------------------------
# Supports what catalog.yaml, SKILL.md frontmatter, profile.yaml and evals use:
# block mappings and sequences, flow {} and [], quoted and plain scalars,
# block scalars (| |- > >-), comments. Anchors, aliases, tags, multi-document
# streams and complex keys raise YamlError instead of being misread.


class YamlError(ValueError):
    """Input is not valid YAML or is outside the supported subset."""


_INT = re.compile(r"^[-+]?(0|[1-9]\d*)$")
_FLOAT = re.compile(r"^[-+]?(\d+\.\d*|\.\d+)([eE][-+]?\d+)?$")
_ESC = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", '"': '"', "/": "/", " ": " "}


def _strip_comment(s: str) -> str:
    """Remove a trailing ' # comment' that is outside quotes."""
    q = None
    for i, c in enumerate(s):
        if q:
            if c == q:
                q = None
        elif c in "\"'" and (i == 0 or s[i - 1] in " [{,:"):
            q = c
        elif c == "#" and (i == 0 or s[i - 1] in " \t"):
            return s[:i].rstrip()
    return s.rstrip()


def _plain(tok: str, no: int):
    if not tok:
        return None
    if tok[0] in "&*!%@`|>" or tok.startswith(("? ", "--- ")):
        raise YamlError(f"line {no}: unsupported YAML construct {tok[:12]!r}")
    low = tok.lower()
    if low in ("null", "~"):
        return None
    if low == "true":
        return True
    if low == "false":
        return False
    if _INT.match(tok):
        return int(tok)
    if _FLOAT.match(tok):
        return float(tok)
    return tok


def _quoted(s: str, pos: int, no: int) -> tuple[str, int]:
    """Parse a quoted scalar starting at s[pos]; return (value, index after)."""
    q = s[pos]
    out = []
    i = pos + 1
    while i < len(s):
        c = s[i]
        if q == "'":
            if c == "'":
                if i + 1 < len(s) and s[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                return "".join(out), i + 1
            out.append(c)
        else:
            if c == "\\":
                n = s[i + 1 : i + 2]
                if n == "u":
                    out.append(chr(int(s[i + 2 : i + 6], 16)))
                    i += 6
                    continue
                if n not in _ESC:
                    raise YamlError(f"line {no}: bad escape \\{n}")
                out.append(_ESC[n])
                i += 2
                continue
            if c == '"':
                return "".join(out), i + 1
            out.append(c)
        i += 1
    raise YamlError(f"line {no}: unterminated quoted string")


def _flow(s: str, no: int):
    """Parse a complete flow value (or scalar) from a single line."""
    pos = 0

    def ws():
        nonlocal pos
        while pos < len(s) and s[pos] == " ":
            pos += 1

    def plain(stops: str) -> str:
        nonlocal pos
        start = pos
        while pos < len(s) and s[pos] not in stops:
            if s[pos] == ":" and ":" in stops and (pos + 1 == len(s) or s[pos + 1] in " ,]}"):
                break
            pos += 1
        return s[start:pos].strip()

    def value(stops: str, key: bool = False):
        nonlocal pos
        ws()
        if pos >= len(s):
            return None
        c = s[pos]
        if c in "\"'":
            v, pos = _quoted(s, pos, no)
            return v
        if c == "[" and not key:
            pos += 1
            out = []
            ws()
            if pos < len(s) and s[pos] == "]":
                pos += 1
                return out
            while True:
                out.append(value(",]"))
                ws()
                if pos < len(s) and s[pos] == ",":
                    pos += 1
                    ws()
                    if pos < len(s) and s[pos] == "]":
                        pos += 1
                        return out
                    continue
                if pos < len(s) and s[pos] == "]":
                    pos += 1
                    return out
                raise YamlError(f"line {no}: expected , or ] in flow sequence")
        if c == "{" and not key:
            pos += 1
            out = {}
            ws()
            if pos < len(s) and s[pos] == "}":
                pos += 1
                return out
            while True:
                k = value(":,}", key=True)
                ws()
                if pos < len(s) and s[pos] == ":":
                    pos += 1
                    v = value(",}")
                else:
                    v = None
                if k in out:
                    raise YamlError(f"line {no}: duplicate key {k!r}")
                out[k] = v
                ws()
                if pos < len(s) and s[pos] == ",":
                    pos += 1
                    ws()
                    if pos < len(s) and s[pos] == "}":
                        pos += 1
                        return out
                    continue
                if pos < len(s) and s[pos] == "}":
                    pos += 1
                    return out
                raise YamlError(f"line {no}: expected , or }} in flow mapping")
        return _plain(plain(stops), no)

    v = value("")
    ws()
    if pos != len(s):
        raise YamlError(f"line {no}: unexpected text after value: {s[pos:]!r}")
    return v


def _split_key(text: str, no: int):
    """Split 'key: rest' -> (key, rest). Returns None if text is not a mapping entry."""
    if text[0] in "\"'":
        key, i = _quoted(text, 0, no)
        if i < len(text) and text[i] == ":" and (i + 1 == len(text) or text[i + 1] == " "):
            return key, text[i + 1 :].strip()
        return None
    if text[0] in "[{":
        return None
    m = re.match(r"^([^:#]+?):(\s|$)", text)
    if not m:
        return None
    key = m.group(1).strip()
    if key.startswith("? "):
        raise YamlError(f"line {no}: complex keys are not supported")
    return key, text[m.end() :].strip()


class _Parser:
    def __init__(self, text: str):
        self.lines = []
        for no, raw in enumerate(text.splitlines(), 1):
            lead = raw[: len(raw) - len(raw.lstrip())]
            if "\t" in lead and raw.strip():
                raise YamlError(f"line {no}: tab indentation is not allowed")
            self.lines.append([no, raw])
        self.i = 0

    def peek(self):
        while self.i < len(self.lines):
            no, raw = self.lines[self.i]
            t = raw.strip()
            if t and not t.startswith("#"):
                return len(raw) - len(raw.lstrip(" ")), t, no
            self.i += 1
        return None

    def parse(self):
        p = self.peek()
        if p and p[1] == "---":
            self.i += 1
            p = self.peek()
        if p is None:
            return None
        if p[0] != 0:
            raise YamlError(f"line {p[2]}: document must start at column 0")
        v = self.block(0)
        p = self.peek()
        if p is not None:
            raise YamlError(f"line {p[2]}: unexpected content {p[1][:30]!r}")
        return v

    @staticmethod
    def _is_seq(t: str) -> bool:
        return t == "-" or t.startswith("- ")

    def block(self, ind: int):
        p = self.peek()
        if self._is_seq(p[1]):
            return self.seq(ind)
        if _split_key(p[1], p[2]) is None:
            # a bare scalar or flow value on its own line(s)
            self.i += 1
            return _flow(_strip_comment(p[1]), p[2])
        return self.map(ind)

    def seq(self, ind: int):
        out = []
        while True:
            p = self.peek()
            if p is None or p[0] < ind:
                return out
            pi, text, no = p
            if pi > ind:
                raise YamlError(f"line {no}: bad indentation")
            if not self._is_seq(text):
                return out
            rest = text[1:].lstrip()
            col = pi + (len(text) - len(rest))
            entry = _split_key(rest, no) if rest else None
            if entry is not None:
                # "- key: value" opens a mapping at the item's column
                self.lines[self.i][1] = " " * col + rest
                out.append(self.map(col))
                continue
            self.i += 1
            out.append(self.value(rest, pi, no, in_seq=True))

    def map(self, ind: int):
        out = {}
        while True:
            p = self.peek()
            if p is None or p[0] < ind:
                return out
            pi, text, no = p
            if pi > ind:
                raise YamlError(f"line {no}: bad indentation")
            if self._is_seq(text):
                return out
            kv = _split_key(text, no)
            if kv is None:
                raise YamlError(f"line {no}: expected 'key: value', got {text[:30]!r}")
            key, rest = kv
            if key in out:
                raise YamlError(f"line {no}: duplicate key {key!r}")
            self.i += 1
            out[key] = self.value(rest, ind, no)

    def value(self, rest: str, ind: int, no: int, in_seq: bool = False):
        rest = _strip_comment(rest)
        if rest == "":
            p = self.peek()
            if p and (p[0] > ind or (p[0] == ind and not in_seq and self._is_seq(p[1]))):
                return self.block(p[0])
            return None
        if rest[0] in "|>":
            return self.block_scalar(rest, ind, no)
        return _flow(rest, no)

    def block_scalar(self, head: str, ind: int, no: int) -> str:
        if head not in ("|", "|-", "|+", ">", ">-", ">+"):
            raise YamlError(f"line {no}: unsupported block scalar header {head!r}")
        style, chomp = head[0], head[1:]
        raw = []
        while self.i < len(self.lines):
            line = self.lines[self.i][1]
            if line.strip() and len(line) - len(line.lstrip(" ")) <= ind:
                break
            raw.append(line)
            self.i += 1
        indents = [len(x) - len(x.lstrip(" ")) for x in raw if x.strip()]
        bi = min(indents) if indents else 0
        body = [x[bi:] if x.strip() else "" for x in raw]
        trailing = 0
        while body and body[-1] == "":
            body.pop()
            trailing += 1
        if style == "|":
            text = "\n".join(body)
        else:
            parts, para = [], []
            for x in body:
                if x == "":
                    parts.append(" ".join(para))
                    para = []
                else:
                    para.append(x)
            parts.append(" ".join(para))
            text = "\n".join(parts)
        if chomp == "-" or not body:
            return text
        return text + "\n" * (1 + trailing if chomp == "+" else 1)


def parse_yaml(text: str):
    """Parse YAML in the supported subset. Raises YamlError outside it."""
    return _Parser(text).parse()


def load_yaml(text: str):
    """Parse YAML, preferring PyYAML when installed (consumer-side files)."""
    try:
        import yaml  # type: ignore[import-not-found]
    except ImportError:
        return parse_yaml(text)
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as e:  # pragma: no cover - depends on PyYAML
        raise YamlError(str(e)) from e


def split_frontmatter(text: str):
    """Return (frontmatter_dict, body_text). Raises YamlError when missing or invalid."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise YamlError("missing frontmatter: file must start with '---'")
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            meta = parse_yaml("".join(lines[1:i]))
            if not isinstance(meta, dict):
                raise YamlError("frontmatter must be a mapping")
            return meta, "".join(lines[i + 1 :])
    raise YamlError("frontmatter is not closed with '---'")


# --------------------------------------------------------------------------
# Errors and exit codes (planning/03 §A)
# --------------------------------------------------------------------------
EXIT_OK, EXIT_FINDINGS, EXIT_USAGE, EXIT_MISSING_DEP = 0, 1, 2, 3


class UsageError(Exception):
    """Bad arguments or configuration (exit 2)."""


class MissingDependency(Exception):
    """A required external tool such as git or sf is not available (exit 3)."""


SEVERITIES = ["info", "low", "medium", "high", "critical"]
FAIL_ON = ["none", "low", "medium", "high", "critical"]


def severity_rank(sev: str) -> int:
    return SEVERITIES.index(sev) if sev in SEVERITIES else 0


def exit_code(findings: list[dict], fail_on: str) -> int:
    if fail_on == "none":
        return EXIT_OK
    limit = severity_rank(fail_on)
    return EXIT_FINDINGS if any(severity_rank(f.get("severity", "info")) >= limit for f in findings) else EXIT_OK


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------
def build_parser(tool: str, version: str, description: str, epilog: str = "",
                 formats: tuple[str, ...] = ("md", "json", "sarif")) -> argparse.ArgumentParser:
    """Argument parser with the common toolkit flags already added."""
    ap = argparse.ArgumentParser(prog=f"{tool}", description=description, epilog=epilog,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--path", default=".", help="target repository path (default: .)")
    ap.add_argument("--format", choices=formats, default="md", help="output format (default: md)")
    ap.add_argument("--output", help="write the report to this file instead of stdout")
    ap.add_argument("--save", action="store_true",
                    help="also save to <paths.reports>/<tool>/<YYYYMMDD-HHMM>.<ext> (default .ey-agents/reports)")
    ap.add_argument("--fail-on", choices=FAIL_ON, default="none",
                    help="exit 1 when a finding is at or above this severity (default: none)")
    ap.add_argument("--profile", help="project profile (default: <path>/.ey-agents/profile.yaml if present)")
    ap.add_argument("--include", action="append", default=[], metavar="GLOB", help="only scan matching paths")
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB", help="skip matching paths")
    ap.add_argument("--quiet", action="store_true", help="suppress progress messages on stderr")
    ap.add_argument("--version", action="version", version=f"{tool} {version}")
    return ap


def target_root(args) -> Path:
    root = Path(args.path).resolve()
    if not root.is_dir():
        raise UsageError(f"--path {args.path!r} is not a directory")
    return root


def log(args, msg: str) -> None:
    if not getattr(args, "quiet", False):
        print(msg, file=sys.stderr)


def run_main(fn) -> int:
    """Call fn() and map toolkit exceptions to exit codes with a clear message."""
    try:
        return fn()
    except UsageError as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_USAGE
    except MissingDependency as e:
        print(f"missing dependency: {e}", file=sys.stderr)
        return EXIT_MISSING_DEP


# --------------------------------------------------------------------------
# Files
# --------------------------------------------------------------------------
IGNORE_DIRS = {".git", "node_modules", "vendor", "dist", "build", "target", ".venv", "venv", "__pycache__",
               ".sfdx", ".sf", ".ey-agents", ".gradle", ".idea", ".vscode", "coverage", ".next", "out"}
GENERATED_RE = re.compile(r"(\.min\.(js|css)$|\.map$|\.lock$|-lock\.json$|\.generated\.|_pb2\.py$|\.g\.cs$)")


def posix_rel(p: Path, root: Path) -> str:
    return p.resolve().relative_to(root.resolve()).as_posix()


def _git_files(root: Path) -> list[str] | None:
    if not shutil.which("git"):
        return None
    try:
        r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root,
                           capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    return [x for x in r.stdout.decode("utf-8", "replace").split("\0") if x]


def _gitignore_patterns(root: Path) -> list[str]:
    gi = root / ".gitignore"
    if not gi.is_file():
        return []
    pats = []
    for line in gi.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "!")):
            pats.append(line.strip("/"))
    return pats


def _ignored(rel: str, patterns: list[str]) -> bool:
    parts = rel.split("/")
    for pat in patterns:
        if "/" in pat:
            if fnmatch.fnmatch(rel, pat) or rel.startswith(pat + "/"):
                return True
        elif any(fnmatch.fnmatch(part, pat) for part in parts):
            return True
    return False


def _glob_match(rel: str, pat: str) -> bool:
    return fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel, pat.rstrip("/") + "/*") or (
        pat.startswith("**/") and fnmatch.fnmatch(rel, pat[3:]))


def iter_files(root: Path, include: list[str] | None = None, exclude: list[str] | None = None,
               suffixes: tuple[str, ...] | None = None, skip_generated: bool = True) -> list[str]:
    """Repository files as sorted POSIX paths relative to root, honouring ignore rules and globs."""
    rels = _git_files(root)
    if rels is None:
        pats = _gitignore_patterns(root)
        rels = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
            for f in filenames:
                rel = posix_rel(Path(dirpath) / f, root)
                if not _ignored(rel, pats):
                    rels.append(rel)
    out = []
    for rel in rels:
        parts = rel.split("/")
        if any(p in IGNORE_DIRS for p in parts[:-1]):
            continue
        if skip_generated and GENERATED_RE.search(parts[-1]):
            continue
        if suffixes and not rel.lower().endswith(suffixes):
            continue
        if include and not any(_glob_match(rel, g) for g in include):
            continue
        if exclude and any(_glob_match(rel, g) for g in exclude):
            continue
        if (root / rel).is_file():
            out.append(rel)
    return sorted(set(out))


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


# --------------------------------------------------------------------------
# Profile
# --------------------------------------------------------------------------
def load_profile(args, root: Path) -> dict:
    """The project profile as a dict ({} when absent). Invalid YAML is a usage error."""
    p = Path(args.profile) if getattr(args, "profile", None) else root / ".ey-agents" / "profile.yaml"
    if not p.is_file():
        if getattr(args, "profile", None):
            raise UsageError(f"profile not found: {p}")
        return {}
    try:
        data = load_yaml(read_text(p))
    except YamlError as e:
        raise UsageError(f"invalid profile {p}: {e}") from e
    return data if isinstance(data, dict) else {}


def profile_get(profile: dict, dotted: str, default=None):
    cur = profile
    for k in dotted.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return default if cur is None else cur


# --------------------------------------------------------------------------
# Subprocess
# --------------------------------------------------------------------------
def run(cmd: list[str], cwd: Path | None = None, timeout: int = 300, env: dict | None = None,
        check_tool: bool = True) -> subprocess.CompletedProcess:
    """Run an allowed external command (git, sf, documented scanners) with shell=False and a timeout."""
    exe = shutil.which(cmd[0])
    if exe is None:
        if check_tool:
            raise MissingDependency(f"'{cmd[0]}' was not found on PATH")
        exe = cmd[0]
    try:
        return subprocess.run([exe, *cmd[1:]], cwd=cwd, capture_output=True, text=True, timeout=timeout,
                              env=env, check=False, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as e:
        raise UsageError(f"'{' '.join(cmd[:3])}' timed out after {timeout}s") from e


def git(args: list[str], root: Path, timeout: int = 120) -> str:
    r = run(["git", *args], cwd=root, timeout=timeout)
    if r.returncode != 0:
        raise UsageError(f"git {' '.join(args)} failed: {r.stderr.strip()[:300]}")
    return r.stdout


def has_git_repo(root: Path) -> bool:
    if not shutil.which("git"):
        return False
    r = run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root, timeout=30)
    return r.returncode == 0 and r.stdout.strip() == "true"


# --------------------------------------------------------------------------
# Secrets hygiene
# --------------------------------------------------------------------------
def fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def redact(value: str, keep: int = 4) -> str:
    """Keep only the first `keep` characters of a secret."""
    return value[:keep] + "…" + f"[redacted {max(len(value) - keep, 0)} chars]"


# --------------------------------------------------------------------------
# Report envelope, Markdown, SARIF
# --------------------------------------------------------------------------
def now_iso() -> str:
    """UTC timestamp; honours SOURCE_DATE_EPOCH for reproducible output."""
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    t = _dt.datetime.fromtimestamp(int(epoch), _dt.timezone.utc) if epoch else _dt.datetime.now(_dt.timezone.utc)
    return t.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def finding(id: str, rule: str, severity: str, message: str, file: str | None = None, line: int | None = None,
            end_line: int | None = None, recommendation: str = "", confidence: str = "high", **extra) -> dict:
    if severity not in SEVERITIES:
        raise ValueError(f"bad severity {severity}")
    f = {"id": id, "rule": rule, "severity": severity, "message": message, "file": file, "line": line,
         "end_line": end_line if end_line is not None else line, "recommendation": recommendation,
         "confidence": confidence}
    f.update(extra)
    return f


def sort_findings(findings: list[dict]) -> list[dict]:
    return sorted(findings, key=lambda f: (-severity_rank(f["severity"]), f.get("file") or "", f.get("line") or 0,
                                           f["rule"]))


def make_report(tool: str, version: str, target: str, summary: dict, findings: list[dict],
                artifacts: dict | None = None) -> dict:
    return {"tool": tool, "version": version, "generated_at": now_iso(), "target": target,
            "summary": summary, "findings": sort_findings(findings), "artifacts": artifacts or {}}


def _cell(v) -> str:
    return "" if v is None else str(v).replace("|", "\\|").replace("\n", " ")


def render_md(report: dict, title: str, summary_lines: list[str], max_rows: int = 50,
              columns: tuple[str, ...] = ("severity", "rule", "location", "message")) -> str:
    """Markdown: title, a 3-5 line summary, then a findings table capped at max_rows."""
    out = [f"# {title}", ""]
    out += [f"- {s}" for s in summary_lines[:5]]
    out.append("")
    fs = report["findings"]
    if not fs:
        out.append("No findings.")
        return "\n".join(out) + "\n"
    out.append("| " + " | ".join(c.capitalize() for c in columns) + " |")
    out.append("|" + "---|" * len(columns))
    for f in fs[:max_rows]:
        row = []
        for c in columns:
            if c == "location":
                loc = f.get("file") or ""
                row.append(f"`{loc}:{f['line']}`" if loc and f.get("line") else (f"`{loc}`" if loc else ""))
            else:
                row.append(_cell(f.get(c)))
        out.append("| " + " | ".join(row) + " |")
    if len(fs) > max_rows:
        out.append("")
        out.append(f"_Showing {max_rows} of {len(fs)} findings. Use `--format json` for the full list._")
    return "\n".join(out) + "\n"


_SARIF_LEVEL = {"critical": "error", "high": "error", "medium": "warning", "low": "note", "info": "note"}


def to_sarif(report: dict, rules: dict[str, str] | None = None, info_uri: str = "") -> dict:
    """SARIF 2.1.0 log for GitHub code scanning."""
    rules = dict(rules or {})
    for f in report["findings"]:
        rules.setdefault(f["rule"], f["message"])
    results = []
    for f in report["findings"]:
        res = {"ruleId": f["rule"], "level": _SARIF_LEVEL.get(f["severity"], "note"),
               "message": {"text": f["message"] + (f" Recommendation: {f['recommendation']}"
                                                    if f.get("recommendation") else "")},
               "properties": {"severity": f["severity"], "confidence": f.get("confidence")}}
        if f.get("file"):
            region = {"startLine": f["line"]} if f.get("line") else None
            loc = {"physicalLocation": {"artifactLocation": {"uri": f["file"]}}}
            if region:
                if f.get("end_line"):
                    region["endLine"] = f["end_line"]
                loc["physicalLocation"]["region"] = region
            res["locations"] = [loc]
        if f.get("fingerprint"):
            res["partialFingerprints"] = {"primaryLocationLineHash": f["fingerprint"]}
        results.append(res)
    driver = {"name": report["tool"], "version": report["version"],
              "rules": [{"id": k, "shortDescription": {"text": v}} for k, v in sorted(rules.items())]}
    if info_uri:
        driver["informationUri"] = info_uri
    return {"$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
            "runs": [{"tool": {"driver": driver}, "results": results}]}



def inside_repo(root: Path | str | None, rel: str | Path, what: str = "path") -> Path:
    """Resolve <root>/<rel> (following symlinks) and refuse anything outside the repository.

    Use for every write whose location comes from a scanned repo (profile values, fixed file names).
    """
    root_p = Path(root or ".").resolve()
    dest = (root_p / rel).resolve()
    if not dest.is_relative_to(root_p):  # also catches absolute paths and symlinks pointing out
        raise UsageError(f"{what} must stay inside the repository, got {str(rel)!r}")
    return dest


def reports_dir(root: Path | str | None, profile: dict | None) -> Path:
    """<root>/<paths.reports>; refuses a profile value that points outside the repository."""
    rel = str(profile_get(profile or {}, "paths.reports", ".ey-agents/reports") or ".ey-agents/reports")
    return inside_repo(root, rel, "paths.reports")


def emit(args, report: dict, md: str, sarif_rules: dict[str, str] | None = None,
         root: Path | None = None, profile: dict | None = None) -> int:
    """Write the report in the chosen format (stdout, --output, --save) and return the exit code."""
    fmt = args.format
    if fmt == "json":
        text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    elif fmt == "sarif":
        text = json.dumps(to_sarif(report, sarif_rules), indent=2, ensure_ascii=False) + "\n"
    else:
        text = md
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        log(args, f"wrote {out}")
    if getattr(args, "save", False):
        base = reports_dir(root, profile)
        stamp = now_iso().replace("-", "").replace(":", "")[:13].replace("T", "-")
        dest = inside_repo(root, base / report["tool"] / f"{stamp}.{fmt}", "report path")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        log(args, f"saved {dest}")
    if not args.output:
        sys.stdout.write(text)
    return exit_code(report["findings"], args.fail_on)


# --------------------------------------------------------------------------
# Safe XML (stdlib only; defusedxml is not allowed)
# --------------------------------------------------------------------------
_DOCTYPE_RE = re.compile(r"<!DOCTYPE[^>\[]*>", re.I)


def safe_xml_fromstring(text: str):
    """Parse XML from a local report or manifest, refusing entity declarations (XXE / billion laughs).

    External-only DOCTYPEs (e.g. JaCoCo, Cobertura) are dropped; DTD internal subsets and ENTITY are rejected.
    """
    import xml.etree.ElementTree as ET  # noqa: S405 - guarded below  # nosec B405

    if re.search(r"<!ENTITY", text, re.I) or re.search(r"<!DOCTYPE[^>]*\[", text, re.I):
        raise ValueError("XML with DTD entity declarations is not accepted")
    return ET.fromstring(_DOCTYPE_RE.sub("", text, count=1))  # noqa: S314 - entities rejected above  # nosec B314
