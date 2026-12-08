#!/usr/bin/env python3
"""Fail if committed generated files differ from a fresh build (planning/01 §8).

Re-runs sync, flatten, the catalog index and plugins, then checks `git status` for the generated paths.
Usage: python tools/check_drift.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_plugins  # noqa: E402
import build_registry  # noqa: E402
import flatten  # noqa: E402
import sync  # noqa: E402
from _lib import ROOT  # noqa: E402

GENERATED = ["skills", "plugins", ".claude-plugin", "cli/catalog.json", "agents", "toolkits"]


def main() -> int:
    root = str(ROOT)
    sync.main(["--root", root])
    flatten.main(["--root", root])
    build_registry.main(["--root", root, "--catalog-only"])
    build_plugins.main(["--root", root])
    r = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", *GENERATED], cwd=ROOT,
                       capture_output=True, text=True, check=False)
    if r.stdout.strip():
        print("drift: generated files are out of date. Run `npm run build` and commit the result:")
        print(r.stdout)
        return 1
    print("drift: generated files are up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
