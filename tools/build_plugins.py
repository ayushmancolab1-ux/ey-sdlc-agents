#!/usr/bin/env python3
"""Build Claude Code plugins and the marketplace (planning/01 §7.4, §8 step 5).

plugins/<bundle-id>/.claude-plugin/plugin.json + plugins/<bundle-id>/skills/<skill>/   (GENERATED, committed)
.claude-plugin/marketplace.json                                                          (GENERATED, committed)
One plugin per bundle in catalog.yaml. Deterministic: no timestamps. Stale plugins are removed.
Usage: python tools/build_plugins.py [--root DIR]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import ROOT  # noqa: E402

OWNER = {"name": "EY SDLC Agents maintainers"}


def dump(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def build(root: Path) -> list[str]:
    catalog = json.loads((root / "cli" / "catalog.json").read_text(encoding="utf-8"))
    version = catalog.get("release") or "0.0.0"
    out = root / "plugins"
    ids = []
    for b in catalog["bundles"]:
        if not b["skills"]:
            continue
        pdir = out / b["id"]
        if pdir.exists():
            shutil.rmtree(pdir)
        for n in b["skills"]:
            shutil.copytree(root / "skills" / n, pdir / "skills" / n)
        dump(pdir / ".claude-plugin" / "plugin.json", {
            "name": b["id"], "version": version, "description": b["description"], "author": OWNER,
            "license": "SEE LICENSE IN LICENSE", "keywords": ["sdlc", "agent-skills", "ey"],
        })
        ids.append(b["id"])
    if out.exists():
        for d in out.iterdir():
            if d.is_dir() and d.name not in ids:
                shutil.rmtree(d)
    dump(root / ".claude-plugin" / "marketplace.json", {
        "name": "ey-sdlc-agents",
        "owner": OWNER,
        "description": f"{catalog['brand'].get('product', 'SDLC Agent Launchpad')} and "
                       f"{catalog['brand'].get('toolkits_name', 'Agent Accelerator Toolkits')}: "
                       "SDLC agents packaged as Agent Skills.",
        "metadata": {"version": version},
        "plugins": [{"name": b["id"], "source": f"./plugins/{b['id']}", "description": b["description"],
                     "version": version, "category": "development"}
                    for b in catalog["bundles"] if b["id"] in ids],
    })
    return ids


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    ids = build(a.root.resolve())
    print(f"plugins: {len(ids)} plugin(s) + .claude-plugin/marketplace.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
