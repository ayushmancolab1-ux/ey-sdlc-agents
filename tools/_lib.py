"""Shared helpers for build tools (stdlib only). Not shipped to users."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shared" / "python"))

from _ey_common import YamlError, parse_yaml, split_frontmatter  # noqa: E402

__all__ = ["ROOT", "YamlError", "parse_yaml", "split_frontmatter", "SourceSkill",
           "load_catalog", "source_skills", "bundle_members", "skill_files", "SKIP_NAMES"]

# Local tool caches never ship (they are gitignored, so counting them would make hashes machine-specific).
SKIP_NAMES = {".gitkeep", ".DS_Store", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache",
              "node_modules", ".venv"}
LAYOUT = {"agents": "launchpad", "toolkits": "toolkit"}


@dataclass(frozen=True)
class SourceSkill:
    name: str
    dir: Path
    catalog: str  # launchpad | toolkit
    group: str    # phase id or kit id

    @property
    def pending(self) -> bool:
        return not (self.dir / "SKILL.md").is_file()


def load_catalog(root: Path = ROOT) -> dict:
    return parse_yaml((root / "catalog.yaml").read_text(encoding="utf-8"))


def source_skills(root: Path = ROOT) -> list[SourceSkill]:
    """Every skill folder under agents/<phase>/ and toolkits/<kit>/, sorted."""
    out = []
    for top, catalog in LAYOUT.items():
        base = root / top
        if not base.is_dir():
            continue
        for group in sorted(p for p in base.iterdir() if p.is_dir()):
            for d in sorted(p for p in group.iterdir() if p.is_dir()):
                out.append(SourceSkill(d.name, d, catalog, group.name))
    return out


def bundle_members(catalog: dict, bundle: dict) -> list[str]:
    """Resolve a bundle's `select` and `skills` into names, in catalog order."""
    sel = bundle.get("select") or {}
    explicit = set(bundle.get("skills") or [])
    names = []
    for s in catalog.get("skills", []):
        kind = "toolkit" if s.get("kit") else "launchpad"
        hit = s["name"] in explicit or (sel and all(
            (k == "catalog" and v == kind) or (k in ("phase", "kit") and s.get(k) == v)
            for k, v in sel.items()))
        if hit:
            names.append(s["name"])
    return names


def skill_files(d: Path) -> list[str]:
    """Relative POSIX paths of a skill's shippable files, sorted."""
    return sorted(
        p.relative_to(d).as_posix() for p in d.rglob("*")
        if p.is_file() and not any(part in SKIP_NAMES for part in p.relative_to(d).parts)
    )
