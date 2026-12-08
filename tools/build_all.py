#!/usr/bin/env python3
"""Run the whole build: sync → flatten → validate --strict → registry → downloads → plugins → site.

Usage: python tools/build_all.py [--no-site] [--skip-scripts]
  --no-site       skip the Astro site build (CI test matrix)
  --skip-scripts  skip running each toolkit script with --help during validation
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_downloads  # noqa: E402
import build_plugins  # noqa: E402
import build_registry  # noqa: E402
import flatten  # noqa: E402
import sync  # noqa: E402
import validate  # noqa: E402
from _lib import ROOT  # noqa: E402


def build_site(root: Path) -> int:
    npm = shutil.which("npm")
    if not npm:
        print("site: npm not found; skipping site build", file=sys.stderr)
        return 1
    return subprocess.run([npm, "run", "build", "--workspace", "catalogue_frontend"], cwd=root, check=False).returncode


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-site", action="store_true")
    ap.add_argument("--skip-scripts", action="store_true")
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    root = a.root.resolve()
    sync.main(["--root", str(root)])
    flatten.main(["--root", str(root)])
    args = ["--root", str(root), "--strict"] + (["--skip-scripts"] if a.skip_scripts else [])
    if validate.main(args) != 0:
        print("build: validation failed", file=sys.stderr)
        return 1
    build_registry.main(["--root", str(root)])
    build_downloads.main(["--root", str(root)])
    build_plugins.main(["--root", str(root)])
    if not a.no_site and (root / "catalogue_frontend" / "package.json").exists():
        if build_site(root) != 0:
            print("build: site build failed", file=sys.stderr)
            return 1
    print("build: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
