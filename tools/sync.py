#!/usr/bin/env python3
"""Vendor shared files into the skill source folders (planning/01 §8 step 1).

- shared/python/_ey_*.py      -> toolkits/<kit>/<skill>/scripts/
- shared/standards-packs/*.md -> agents/02-code-development/ey-coding-standards/references/packs/
- shared/snippets/project-context.md -> every SKILL.md, between the ey:project-context markers
  (inserted right under '## Before you start' when the markers are missing)

Idempotent: files are only written when their content changes. Stale vendored files are removed.
Usage: python tools/sync.py [--root DIR]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lib import ROOT, load_catalog, source_skills  # noqa: E402

START, END = "<!-- ey:project-context:start -->", "<!-- ey:project-context:end -->"
PACKS_SKILL = ("02-code-development", "ey-coding-standards")


def _write(path: Path, content: str | bytes, changed: list[str], root: Path) -> None:
    old = path.read_bytes() if path.exists() else None
    data = content.encode("utf-8") if isinstance(content, str) else content
    if old != data:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        changed.append(path.relative_to(root).as_posix())


def _mirror(src_files: list[Path], dest: Path, pattern: str, changed: list[str], root: Path) -> None:
    keep = {f.name for f in src_files}
    for f in src_files:
        _write(dest / f.name, f.read_bytes(), changed, root)
    if dest.is_dir():
        for old in dest.glob(pattern):
            if old.name not in keep:
                old.unlink()
                changed.append(f"removed {old.relative_to(root).as_posix()}")


def insert_snippet(text: str, snippet: str) -> str:
    block = f"{START}\n{snippet.strip()}\n{END}"
    if START in text and END in text:
        return re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, count=1, flags=re.S)
    m = re.search(r"^## Before you start[^\n]*\n", text, flags=re.M)
    if not m:
        return text  # the validator reports the missing section
    return text[: m.end()] + "\n" + block + "\n" + text[m.end():]


def sync(root: Path) -> list[str]:
    changed: list[str] = []
    cat = load_catalog(root)
    shared_py = sorted((root / "shared" / "python").glob("_ey_*.py"))
    packs = sorted((root / "shared" / "standards-packs").glob("*.md"))
    snippet = (root / "shared" / "snippets" / "project-context.md").read_text(encoding="utf-8")
    snippet = snippet.replace("{{repo}}", cat["repo"]["github"])
    for sk in source_skills(root):
        if sk.pending:
            continue
        if sk.catalog == "toolkit":
            _mirror(shared_py, sk.dir / "scripts", "_ey_*.py", changed, root)
        if (sk.group, sk.name) == PACKS_SKILL and packs:
            _mirror(packs, sk.dir / "references" / "packs", "*.md", changed, root)
        md = sk.dir / "SKILL.md"
        text = md.read_text(encoding="utf-8")
        _write(md, insert_snippet(text, snippet), changed, root)
    return changed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    changed = sync(a.root.resolve())
    for c in changed:
        print(f"sync: {c}")
    print(f"sync: {len(changed)} file(s) updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
