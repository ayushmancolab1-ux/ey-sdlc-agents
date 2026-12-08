#!/usr/bin/env python3
"""Build the skill index (planning/01 §8 step 3).

Writes:
  cli/catalog.json    GENERATED, committed, deterministic: what the CLI and site need (no timestamps)
  dist/registry.json  catalog.json + generated_at, parsed SKILL.md sections, scripts, badges,
                      per-skill changelog from git and toolkit sample output (for the site)

Usage: python tools/build_registry.py [--root DIR] [--catalog-only]
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import ROOT, bundle_members, load_catalog, skill_files, source_skills, split_frontmatter  # noqa: E402

SCHEMA_VERSION = 1
BANNER = "REPLACE WITH HCL OFFICIAL"
CTX_BLOCK = re.compile(r"<!-- ey:project-context:start -->.*?<!-- ey:project-context:end -->\n?", re.S)


def file_sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tree_sha(d: Path, files: list[str]) -> str:
    """sha256 over '<path>\\n<sha256>\\n' for each file (POSIX path, sorted). The CLI computes the same."""
    h = hashlib.sha256()
    for rel in files:
        h.update(f"{rel}\n{file_sha(d / rel)}\n".encode())
    return h.hexdigest()


def sections(body: str) -> dict:
    """Split a SKILL.md body into {'title', 'purpose', '<heading>': text}."""
    body = CTX_BLOCK.sub("", body)
    out: dict[str, str] = {}
    m = re.search(r"^# (.+)$", body, re.M)
    out["title"] = m.group(1).strip() if m else ""
    parts = re.split(r"^## (.+)$", body, flags=re.M)
    intro = re.sub(r"^# .+$", "", parts[0], flags=re.M).strip()
    out["purpose"] = intro.split("\n\n")[0].strip()
    for i in range(1, len(parts), 2):
        out[parts[i].strip()] = parts[i + 1].strip()
    return out


def script_info(p: Path) -> dict:
    tree = ast.parse(p.read_text(encoding="utf-8"))
    doc = (ast.get_docstring(tree) or "").strip().splitlines()
    example = ""
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "EPILOG" for t in node.targets):
            text = node.value.value if isinstance(node.value, ast.Constant) else ""
            lines = [ln.strip() for ln in str(text).splitlines()]
            if "examples:" in lines:
                nxt = lines[lines.index("examples:") + 1:]
                example = next((ln.split("  #")[0].strip() for ln in nxt if ln), "")
    return {"name": p.name, "purpose": doc[0] if doc else "", "example": example}


def changelog(root: Path, md: Path) -> list[dict]:
    """Versions of metadata.version over git history (newest first), collapsed."""
    rel = md.relative_to(root).as_posix()
    try:
        log = subprocess.run(["git", "log", "--format=%H%x1f%cs%x1f%s", "--", rel], cwd=root,
                             capture_output=True, text=True, timeout=60, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    out: list[dict] = []
    for line in log.splitlines():
        sha, date, subject = line.split("\x1f", 2)
        show = subprocess.run(["git", "show", f"{sha}:{rel}"], cwd=root, capture_output=True, text=True,
                              timeout=60, check=False)
        m = re.search(r'^\s+version:\s*"?([^"\s]+)"?', show.stdout, re.M)
        version = m.group(1) if m else "?"
        if out and out[-1]["version"] == version:
            out[-1].update(date=date, subject=subject)  # keep the commit that introduced the version
        else:
            out.append({"version": version, "date": date, "subject": subject})
    return out


def read_template(root: Path, rel: str) -> str:
    return (root / rel).read_text(encoding="utf-8")


def build_catalog(root: Path) -> dict:
    """Deterministic index (no timestamps): committed as cli/catalog.json."""
    cat = load_catalog(root)
    entries = {e["name"]: e for e in cat["skills"]}
    skills = []
    for sk in source_skills(root):
        if sk.pending or sk.name not in entries:
            continue
        e = entries[sk.name]
        meta, _ = split_frontmatter((sk.dir / "SKILL.md").read_text(encoding="utf-8"))
        files = skill_files(sk.dir)
        rec = {
            "name": sk.name, "display": e["display"], "card": e["card"], "catalog": sk.catalog,
            "phase": e.get("phase"), "kit": e.get("kit"), "order": e["order"], "icon": e["icon"],
            "version": str(meta["metadata"]["version"]), "description": meta["description"],
            "requires": meta.get("compatibility") or "",
            "deprecated": meta["metadata"].get("deprecated") or "",
            "files": files, "size": sum((sk.dir / f).stat().st_size for f in files),
            "sha256": tree_sha(sk.dir, files),
            "source": sk.dir.relative_to(root).as_posix(),
        }
        skills.append({k: v for k, v in rec.items() if v is not None})
    order = {e["name"]: i for i, e in enumerate(cat["skills"])}
    skills.sort(key=lambda s: order[s["name"]])
    bundles = [{"id": b["id"], "title": b["title"], "description": b.get("description", ""),
                "skills": [n for n in bundle_members(cat, b) if any(s["name"] == n for s in skills)],
                "suggests": b.get("suggests") or []} for b in cat.get("bundles", [])]
    return {
        "schema_version": SCHEMA_VERSION, "release": cat.get("release", ""), "prefix": cat["prefix"],
        "brand": cat.get("brand", {}), "repo": cat["repo"], "license": cat.get("license", ""),
        "tools": cat["tools"], "phases": cat["phases"], "kits": cat["kits"], "bundles": bundles,
        "skills": skills,
        "templates": {"profile": read_template(root, "shared/templates/profile.yaml"),
                      "bundle_readme": read_template(root, "shared/templates/bundle-readme.txt")},
    }


def build_registry(root: Path, catalog: dict) -> dict:
    reg = json.loads(json.dumps(catalog))
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    now = datetime.fromtimestamp(int(epoch), timezone.utc) if epoch else datetime.now(timezone.utc)
    reg["generated_at"] = now.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    toolkit_names = {s["name"] for s in reg["skills"] if s["catalog"] == "toolkit"}
    all_names = {s["name"] for s in reg["skills"]}
    for s in reg["skills"]:
        d = root / s["source"]
        text = (d / "SKILL.md").read_text(encoding="utf-8")
        _, body = split_frontmatter(text)
        sec = sections(body)
        works = sec.get("Works with", "")
        s["sections"] = {k: sec.get(k, "") for k in ("title", "purpose", "When to use", "When not to use",
                                                     "Workflow", "Scripts", "Output", "Human gate",
                                                     "Guardrails", "Works with")}
        s["works_with"] = sorted(n for n in set(re.findall(r"\bey-[a-z0-9-]+\b", works)) & all_names
                                 if n != s["name"])
        s["skill_md"] = text
        s["file_sizes"] = {f: (d / f).stat().st_size for f in s["files"]}
        mds = [d / f for f in s["files"] if f.endswith(".md")]
        s["badges"] = {
            "draft_standards": any(BANNER in p.read_text(encoding="utf-8") for p in mds),
            "uses_toolkit": s["catalog"] == "launchpad" and bool(set(s["works_with"]) & toolkit_names),
            "salesforce": "salesforce" in s["name"] or s["name"].startswith(("ey-sf-", "ey-apex"))
                          or s.get("kit") == "salesforce",
        }
        s["scripts"] = [script_info(d / f) for f in s["files"]
                        if f.startswith("scripts/") and f.endswith(".py") and not Path(f).name.startswith("_")]
        s["changelog"] = changelog(root, d / "SKILL.md")
        golden = root / "tests" / "skills" / s["name"] / "golden" / "sample.json"
        if golden.is_file():
            g = json.loads(golden.read_text(encoding="utf-8"))
            s["sample_output"] = {"summary": g.get("summary", {}), "findings": g.get("findings", [])[:3],
                                  "total_findings": len(g.get("findings", []))}
    reg["counts"] = {"launchpad": sum(s["catalog"] == "launchpad" for s in reg["skills"]),
                     "toolkit": len(toolkit_names)}
    return reg


def write_json(path: Path, data: dict) -> bool:
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    old = path.read_text(encoding="utf-8") if path.exists() else None
    if old == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--catalog-only", action="store_true", help="only write cli/catalog.json")
    a = ap.parse_args(argv)
    root = a.root.resolve()
    catalog = build_catalog(root)
    write_json(root / "cli" / "catalog.json", catalog)
    print(f"registry: cli/catalog.json ({len(catalog['skills'])} skills, {len(catalog['bundles'])} bundles)")
    if not a.catalog_only:
        write_json(root / "dist" / "registry.json", build_registry(root, catalog))
        print("registry: dist/registry.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
