#!/usr/bin/env python3
"""Build install-ready zips (planning/01 §7.3, §8 step 4).

dist/downloads/skill/<tool>/<skill>.zip
dist/downloads/bundle/<tool>/<bundle>.zip
dist/downloads/ey-sdlc-all-<tool>.zip

Each zip is rooted so that unzipping at the repository root places files correctly:
  <tool project dir>/<skill>/...  +  .ey-agents/profile.template.yaml  +  EY-AGENTS-README.txt
Zips are deterministic (fixed timestamps, sorted entries): the same input gives the same bytes.
Usage: python tools/build_downloads.py [--root DIR]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import ROOT  # noqa: E402

FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def invoke_help(tool: dict) -> str:
    if tool["invoke"]:
        ex = tool["invoke"].replace("{name}", "ey-code-review")
        return (f"In {tool['label']}, ask naturally (skills trigger on their description) or invoke one "
                f"directly, e.g. {ex}")
    return f"In {tool['label']}, ask naturally: skills trigger on their description."


def readme(catalog: dict, tool: dict, names: list[str]) -> str:
    by = {s["name"]: s for s in catalog["skills"]}
    lines = "\n".join(f"  - {n} ({by[n]['display']}, v{by[n]['version']})" for n in names)
    t = catalog["templates"]["bundle_readme"]
    for k, v in {"tool_label": tool["label"], "dir": tool["project"], "count": str(len(names)), "skills": lines,
                 "invoke_help": invoke_help(tool), "repo": catalog["repo"]["github"], "tool_id": tool["id"]}.items():
        t = t.replace("{{" + k + "}}", v)
    return t


def _add(z: zipfile.ZipFile, arcname: str, data: bytes, executable: bool = False) -> None:
    info = zipfile.ZipInfo(arcname, FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o755 if executable else 0o644) << 16
    z.writestr(info, data)


def write_zip(dest: Path, root: Path, catalog: dict, tool: dict, names: list[str]) -> None:
    by = {s["name"]: s for s in catalog["skills"]}
    entries: dict[str, tuple[bytes, bool]] = {}
    for n in names:
        src = root / "skills" / n
        for rel in by[n]["files"]:
            exe = rel.startswith("scripts/") and rel.endswith(".py") and not rel.split("/")[-1].startswith("_")
            entries[f"{tool['project']}/{n}/{rel}"] = ((src / rel).read_bytes(), exe)
    entries[".ey-agents/profile.template.yaml"] = (catalog["templates"]["profile"].encode(), False)
    entries["EY-AGENTS-README.txt"] = (readme(catalog, tool, names).encode(), False)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w") as z:
        for arc in sorted(entries):
            _add(z, arc, *entries[arc])


def build(root: Path) -> int:
    catalog = json.loads((root / "cli" / "catalog.json").read_text(encoding="utf-8"))
    out = root / "dist" / "downloads"
    if out.exists():
        shutil.rmtree(out)
    count = 0
    every = [s["name"] for s in catalog["skills"]]
    for tool in catalog["tools"]:
        for n in every:
            write_zip(out / "skill" / tool["id"] / f"{n}.zip", root, catalog, tool, [n])
            count += 1
        for b in catalog["bundles"]:
            write_zip(out / "bundle" / tool["id"] / f"{b['id']}.zip", root, catalog, tool, b["skills"])
            count += 1
        write_zip(out / f"ey-sdlc-all-{tool['id']}.zip", root, catalog, tool, every)
        count += 1
    return count


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    n = build(a.root.resolve())
    print(f"downloads: {n} zip(s) in dist/downloads/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
