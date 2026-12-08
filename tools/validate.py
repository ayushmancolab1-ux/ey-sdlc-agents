#!/usr/bin/env python3
"""Validate every skill against the Agent Skills spec and the house rules (planning/01 §8).

Usage: python tools/validate.py [--strict] [--root DIR] [--skip-scripts]

  --strict        folders still holding only .gitkeep are errors (CI and build use this)
  --skip-scripts  do not run each toolkit script with --help (faster local runs)

Exit codes: 0 ok, 1 validation errors.
"""
from __future__ import annotations

import argparse
import difflib
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import ROOT, YamlError, load_catalog, parse_yaml, source_skills, split_frontmatter  # noqa: E402

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata"}
HEADINGS = ["When to use", "When not to use", "Before you start", "Workflow", "Scripts",
            "Output", "Human gate", "Guardrails", "Works with"]
OPTIONAL = {"Human gate", "Scripts"}
MARKER_START = "<!-- ey:project-context:start -->"
BANNER = "REPLACE WITH HCL OFFICIAL"
SKILL_MAX, SKILL_HARD, REF_MAX = 300, 500, 400
SIMILARITY_MAX = 0.8
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SECRET_PATTERNS = [
    ("aws-access-key", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("private-key", re.compile(r"-----BEGIN (RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----")),
    ("github-token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("stripe-key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{20,}")),
    ("sf-session", re.compile(r"\b00D[A-Za-z0-9]{12,15}![A-Za-z0-9._]{40,}")),
]
SCAN_SKIP_DIRS = {".git", "node_modules", ".venv", "dist", "skills", "plugins", "__pycache__",
                  ".astro", ".pytest_cache", ".ruff_cache", "planning"}
TEXT_EXT = {".md", ".py", ".yaml", ".yml", ".json", ".js", ".mjs", ".ts", ".astro", ".css",
            ".txt", ".toml", ".xml", ".csv", ".cls", ".trigger", ".html", ".sh"}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.checked = 0
        self.total = 0

    def err(self, where: str, msg: str) -> None:
        self.errors.append(f"ERROR {where}: {msg}")

    def warn(self, where: str, msg: str) -> None:
        self.warnings.append(f"WARN  {where}: {msg}")


def _rel(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def h2_headings(body: str) -> list[str]:
    """H2 headings outside fenced code blocks."""
    out, fence = [], False
    for line in body.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence and line.startswith("## "):
            out.append(line[3:].strip())
    return out


def check_headings(body: str, toolkit: bool, where: str, r: Report) -> None:
    lines = [ln for ln in body.splitlines() if ln.strip()]
    if not lines or not lines[0].startswith("# "):
        r.err(where, "body must start with '# <Display name>'")
    found = h2_headings(body)
    for h in found:
        if h not in HEADINGS:
            r.err(where, f"unexpected section '## {h}' (allowed: {', '.join(HEADINGS)})")
    known = [h for h in found if h in HEADINGS]
    if known != sorted(known, key=HEADINGS.index) or len(set(known)) != len(known):
        r.err(where, f"sections out of order or repeated: {known}")
    for h in HEADINGS:
        if h in OPTIONAL:
            continue
        if h not in found:
            r.err(where, f"missing section '## {h}'")
    if toolkit and "Scripts" not in found:
        r.err(where, "toolkit skill needs a '## Scripts' section")
    if not toolkit and "Scripts" in found:
        r.err(where, "launchpad skills do not ship scripts; remove '## Scripts'")
    if MARKER_START not in body:
        r.err(where, "project-context marker block missing (run tools/sync.py)")


def check_links(md: Path, root: Path, r: Report) -> None:
    text = md.read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    for target in LINK_RE.findall(text):
        if re.match(r"^[a-z]+:", target) or target.startswith("#"):
            continue
        path = target.split("#", 1)[0]
        if not (md.parent / path).exists():
            r.err(_rel(md, root), f"broken relative link '{target}'")


def check_skill(sk, entry: dict | None, root: Path, r: Report, run_scripts: bool) -> str | None:
    """Validate one skill folder; return its description (for the similarity check)."""
    where = _rel(sk.dir, root)
    md = sk.dir / "SKILL.md"
    text = md.read_text(encoding="utf-8")
    try:
        meta, body = split_frontmatter(text)
    except YamlError as e:
        r.err(where, f"frontmatter: {e}")
        return None
    toolkit = sk.catalog == "toolkit"

    for k in meta:
        if k not in ALLOWED_KEYS:
            r.err(where, f"frontmatter key '{k}' is not in the portable subset {sorted(ALLOWED_KEYS)}")
    name = meta.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name) or len(name) > 64:
        r.err(where, f"invalid name {name!r}")
    if name != sk.name:
        r.err(where, f"name {name!r} must equal folder name {sk.name!r}")
    desc = meta.get("description")
    if not isinstance(desc, str) or not 1 <= len(desc) <= 1024:
        r.err(where, "description must be a string of 1-1024 characters")
        desc = None
    elif "Not for" not in desc:
        r.err(where, "description needs a 'Not for …' boundary")
    if not isinstance(meta.get("license"), str):
        r.err(where, "license is required")
    comp = meta.get("compatibility")
    if toolkit:
        if not isinstance(comp, str) or not 1 <= len(comp) <= 500:
            r.err(where, "toolkit skills need compatibility (1-500 chars)")
    elif comp is not None:
        r.err(where, "compatibility is for toolkit skills only")

    m = meta.get("metadata")
    if not isinstance(m, dict):
        r.err(where, "metadata mapping is required")
        m = {}
    if not SEMVER_RE.match(str(m.get("version", ""))):
        r.err(where, f"metadata.version must be semver, got {m.get('version')!r}")
    if m.get("catalog") != sk.catalog:
        r.err(where, f"metadata.catalog must be {sk.catalog!r}")
    gkey = "kit" if toolkit else "phase"
    if m.get(gkey) != sk.group:
        r.err(where, f"metadata.{gkey} must be {sk.group!r} (its folder)")
    if entry is not None and entry.get(gkey) != sk.group:
        r.err(where, f"catalog.yaml puts it in {entry.get(gkey)!r} but the folder is {sk.group!r}")

    check_headings(body, toolkit, where, r)
    n = len(text.splitlines())
    if n > SKILL_HARD:
        r.err(where, f"SKILL.md has {n} lines (spec limit {SKILL_HARD})")
    elif n > SKILL_MAX:
        r.err(where, f"SKILL.md has {n} lines (house limit {SKILL_MAX}); move detail to references/")

    for f in sorted(sk.dir.rglob("*.md")):
        check_links(f, root, r)
        if f.parent.name == "references" or "references" in f.relative_to(sk.dir).parts[:1]:
            refn = len(f.read_text(encoding="utf-8").splitlines())
            if refn > REF_MAX:
                r.err(_rel(f, root), f"{refn} lines (limit {REF_MAX})")

    if toolkit:
        scripts = sorted(p for p in (sk.dir / "scripts").glob("*.py") if not p.name.startswith("_"))
        if not scripts:
            r.err(where, "toolkit skill needs an entry point in scripts/")
        if run_scripts:
            for s in scripts:
                try:
                    res = subprocess.run([sys.executable, str(s), "--help"], cwd=sk.dir,
                                         capture_output=True, text=True, timeout=60)
                    ok = res.returncode == 0
                except subprocess.TimeoutExpired:
                    ok = False
                if not ok:
                    r.err(_rel(s, root), "'--help' did not exit 0")

    ev = root / "evals" / f"{sk.name}.yaml"
    if not ev.is_file():
        r.err(where, f"missing evals/{sk.name}.yaml")
    else:
        try:
            data = parse_yaml(ev.read_text(encoding="utf-8")) or {}
            for key in ("should_trigger", "should_not_trigger"):
                if len(data.get(key) or []) < 5:
                    r.err(_rel(ev, root), f"needs >= 5 {key} prompts")
        except YamlError as e:
            r.err(_rel(ev, root), str(e))

    if shutil.which("skills-ref"):
        res = subprocess.run(["skills-ref", "validate", str(sk.dir)], capture_output=True, text=True)
        if res.returncode != 0:
            r.err(where, f"skills-ref: {(res.stdout + res.stderr).strip()[:300]}")
    return desc


def check_catalog(cat: dict, skills, r: Report) -> dict:
    phases = {p["id"] for p in cat.get("phases", [])}
    kits = {k["id"] for k in cat.get("kits", [])}
    entries: dict[str, dict] = {}
    for e in cat.get("skills", []):
        n = e.get("name")
        if n in entries:
            r.err("catalog.yaml", f"duplicate skill {n}")
        entries[n] = e
        if bool(e.get("phase")) == bool(e.get("kit")):
            r.err("catalog.yaml", f"{n}: needs exactly one of phase or kit")
        if e.get("phase") and e["phase"] not in phases:
            r.err("catalog.yaml", f"{n}: unknown phase {e['phase']}")
        if e.get("kit") and e["kit"] not in kits:
            r.err("catalog.yaml", f"{n}: unknown kit {e['kit']}")
        for k in ("display", "card", "icon", "order"):
            if not e.get(k):
                r.err("catalog.yaml", f"{n}: missing {k}")
    seen: dict[str, str] = {}
    for sk in skills:
        if sk.name in seen:
            r.err(sk.dir.name, f"folder name not unique: {seen[sk.name]} and {sk.group}/{sk.name}")
        seen[sk.name] = f"{sk.group}/{sk.name}"
        if sk.name not in entries:
            r.err(sk.name, "folder has no entry in catalog.yaml")
    for n, e in entries.items():
        if n not in seen:
            top = "toolkits/" + str(e.get("kit")) if e.get("kit") else "agents/" + str(e.get("phase"))
            r.err("catalog.yaml", f"{n}: no folder at {top}/{n}")
    for b in cat.get("bundles", []):
        for n in b.get("skills") or []:
            if n not in entries:
                r.err("catalog.yaml", f"bundle {b.get('id')}: unknown skill {n}")
        for k in b.get("suggests") or []:
            if k not in kits:
                r.err("catalog.yaml", f"bundle {b.get('id')}: unknown kit {k}")
    return entries


def check_secrets(root: Path, r: Report) -> None:
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if not p.is_file() or p.suffix not in TEXT_EXT or set(rel.parts) & SCAN_SKIP_DIRS:
            continue
        if rel.parts[:2] == ("tools", "validate.py"):
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for rule, rx in SECRET_PATTERNS:
            m = rx.search(text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                r.err(f"{rel.as_posix()}:{line}", f"looks like a secret ({rule}); build test fixtures at runtime")


def validate(root: Path, strict: bool, run_scripts: bool) -> Report:
    r = Report()
    try:
        cat = load_catalog(root)
    except (OSError, YamlError) as e:
        r.err("catalog.yaml", str(e))
        return r
    skills = source_skills(root)
    entries = check_catalog(cat, skills, r)
    descs: dict[str, str] = {}
    banner = 0
    for sk in skills:
        if sk.pending:
            (r.err if strict else r.warn)(_rel(sk.dir, root), "pending: no SKILL.md yet")
            continue
        leftovers = [p for p in sk.dir.iterdir() if p.name == ".gitkeep"]
        if leftovers:
            r.warn(_rel(sk.dir, root), "delete .gitkeep now that the folder has real files")
        d = check_skill(sk, entries.get(sk.name), root, r, run_scripts)
        if d:
            descs[sk.name] = d
        if any(BANNER in f.read_text(encoding="utf-8", errors="ignore")
               for f in sk.dir.rglob("*.md")):
            banner += 1
    names = sorted(descs)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ratio = difflib.SequenceMatcher(None, descs[a], descs[b]).ratio()
            if ratio >= SIMILARITY_MAX:
                r.err(a, f"description too similar to {b} ({ratio:.2f} >= {SIMILARITY_MAX})")
    check_secrets(root, r)
    if banner:
        r.warn("standards", f"{banner} skill(s) still carry '{BANNER}' placeholder content")
    r.total = len(skills)
    r.checked = r.total - sum(sk.pending for sk in skills)
    return r


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--strict", action="store_true", help="treat pending skill folders as errors")
    ap.add_argument("--root", type=Path, default=ROOT, help="repository root (default: this repo)")
    ap.add_argument("--skip-scripts", action="store_true", help="skip running toolkit scripts with --help")
    a = ap.parse_args(argv)
    r = validate(a.root.resolve(), a.strict, not a.skip_scripts)
    for line in r.warnings + r.errors:
        print(line)
    print(f"validate: {r.checked}/{r.total} skills checked, {len(r.errors)} error(s), {len(r.warnings)} warning(s)")
    return 1 if r.errors else 0


if __name__ == "__main__":
    sys.exit(main())
