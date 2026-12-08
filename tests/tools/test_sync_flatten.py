import flatten
import sync

from tests.tools.helpers import make_repo, skill_md


def test_sync_is_idempotent_and_flatten_mirrors(tmp_path):
    make_repo(tmp_path, [("ey-a", "01-p", "launchpad"), ("ey-t", "k", "toolkit"), ("ey-p", "02-q", "launchpad")])
    (tmp_path / "agents/01-p/ey-a/SKILL.md").write_text(skill_md("ey-a", "01-p"))
    (tmp_path / "agents/01-p/ey-a/.gitkeep").write_text("")
    t = tmp_path / "toolkits/k/ey-t"
    (t / "SKILL.md").write_text(skill_md("ey-t", "k", catalog="toolkit", scripts=True))
    (t / "scripts").mkdir()
    (t / "scripts" / "_ey_stale.py").write_text("")
    first = sync.sync(tmp_path)
    assert any("ey-a/SKILL.md" in c for c in first)
    assert not (t / "scripts" / "_ey_stale.py").exists()
    text = (tmp_path / "agents/01-p/ey-a/SKILL.md").read_text()
    assert sync.START in text and "npx github:ORG/repo init" in text
    assert sync.sync(tmp_path) == []  # idempotent

    (tmp_path / "skills" / "ey-old").mkdir(parents=True)
    names = flatten.flatten(tmp_path)
    assert names == ["ey-a", "ey-t"]  # pending ey-p skipped
    assert not (tmp_path / "skills" / "ey-old").exists()
    assert not (tmp_path / "skills" / "ey-a" / ".gitkeep").exists()
    assert (tmp_path / "skills" / "ey-t" / "scripts" / "_ey_common.py").exists()


def test_packs_are_mirrored(tmp_path):
    make_repo(tmp_path, [("ey-coding-standards", "02-code-development", "launchpad")])
    d = tmp_path / "agents/02-code-development/ey-coding-standards"
    (d / "SKILL.md").write_text(skill_md("ey-coding-standards", "02-code-development"))
    (tmp_path / "shared/standards-packs/demo.md").write_text("# demo\n")
    sync.sync(tmp_path)
    assert (d / "references/packs/demo.md").read_text() == "# demo\n"


def test_insert_snippet_without_section_is_noop():
    assert sync.insert_snippet("# T\n## Workflow\n", "x") == "# T\n## Workflow\n"


def test_mains(tmp_path, capsys):
    make_repo(tmp_path, [("ey-a", "01-p", "launchpad")])
    assert sync.main(["--root", str(tmp_path)]) == 0
    assert flatten.main(["--root", str(tmp_path)]) == 0
    assert "flatten: 0 skill(s)" in capsys.readouterr().out


def test_skip_names_match_cli():
    import re

    from _lib import SKIP_NAMES

    from tests.conftest import ROOT

    js = (ROOT / "cli/src/fsutil.js").read_text()
    cli = set(re.findall(r"'([^']+)'", re.search(r"const SKIP = new Set\(\[(.*?)\]\)", js).group(1)))
    assert cli == SKIP_NAMES
