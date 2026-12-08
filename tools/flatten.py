#!/usr/bin/env python3
"""Copy agents/<phase>/<skill>/ and toolkits/<kit>/<skill>/ into the flat, GENERATED skills/<skill>/.

skills/ is committed so gh skill, npx skills and Copilot discovery work straight from GitHub.
Never edit skills/ by hand. Stale folders are removed; .gitkeep and caches are skipped.
Usage: python tools/flatten.py [--root DIR]
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import ROOT, SKIP_NAMES, source_skills  # noqa: E402


def flatten(root: Path) -> list[str]:
    out = root / "skills"
    out.mkdir(exist_ok=True)
    names = []
    for sk in source_skills(root):
        if sk.pending:
            continue
        dest = out / sk.name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(sk.dir, dest, ignore=shutil.ignore_patterns(*SKIP_NAMES, "*.pyc"))
        names.append(sk.name)
    for d in out.iterdir():
        if d.is_dir() and d.name not in names:
            shutil.rmtree(d)
    return names


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    names = flatten(a.root.resolve())
    print(f"flatten: {len(names)} skill(s) in skills/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
