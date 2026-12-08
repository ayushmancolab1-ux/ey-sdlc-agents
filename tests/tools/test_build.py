import json
import subprocess
import zipfile

import build_all
import build_downloads
import build_plugins
import build_registry
import flatten
import sync

from tests.tools.helpers import make_repo, skill_md


def _repo(tmp_path):
    make_repo(tmp_path, [("ey-a", "01-p", "launchpad"), ("ey-t", "k", "toolkit")])
    cat = tmp_path / "catalog.yaml"
    tools = (
        'tools:\n  - { id: claude-code, label: "Claude Code", icon: c.svg, invoke: "/{name}", '
        'project: ".claude/skills", global: "~/.claude/skills" }\n'
        '  - { id: codex, label: "Codex", icon: x.svg, invoke: "", project: ".agents/skills", global: "" }\n'
    )
    text = cat.read_text().replace("prefix: ey-\n", 'prefix: ey-\nrelease: "2026.12.1"\n' + tools)
    text = text.replace(
        "bundles: []",
        "bundles:\n  - { id: all-p, title: P, description: d, select: { catalog: launchpad } }"
        "\n  - { id: empty, title: E, description: d, skills: [] }",
    )
    cat.write_text(text)
    (tmp_path / "agents/01-p/ey-a/SKILL.md").write_text(
        skill_md("ey-a", "01-p", desc="Reviews x. Not for y (use ey-t).").replace(
            "## Works with\nx", "## Works with\nUse ey-t."
        )
    )
    (tmp_path / "agents/01-p/ey-a/ref.md").write_text("> REPLACE WITH HCL OFFICIAL\n")
    t = tmp_path / "toolkits/k/ey-t"
    (t / "SKILL.md").write_text(
        skill_md("ey-t", "k", catalog="toolkit", scripts=True, desc="Scans z. Not for w (use ey-a).")
    )
    (t / "scripts").mkdir()
    (t / "scripts/tool.py").write_text(
        '"""Scan things."""\nEPILOG = """examples:\n  python3 scripts/tool.py --path .  # x\n"""\n'
    )
    g = tmp_path / "tests/skills/ey-t/golden"
    g.mkdir(parents=True)
    (g / "sample.json").write_text(json.dumps({"summary": {"n": 1}, "findings": [{"id": 1}] * 5}))
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    sync.sync(tmp_path)
    flatten.flatten(tmp_path)
    subprocess.run(["git", "-c", "user.email=a@b.invalid", "-c", "user.name=a", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=a@b.invalid",
            "-c",
            "user.name=a",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-qm",
            "feat: init",
        ],
        cwd=tmp_path,
        check=True,
    )
    return tmp_path


def test_registry_catalog_downloads_plugins(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    assert build_registry.main(["--root", str(root)]) == 0
    cat = json.loads((root / "cli/catalog.json").read_text())
    assert [s["name"] for s in cat["skills"]] == ["ey-a", "ey-t"]
    assert cat["bundles"][0]["skills"] == ["ey-a"] and "generated_at" not in cat
    assert "profile" in cat["templates"] and "{{tool_label}}" in cat["templates"]["bundle_readme"]
    reg = json.loads((root / "dist/registry.json").read_text())
    a, t = reg["skills"]
    assert reg["generated_at"] == "2023-11-14T22:13:20Z" and reg["counts"] == {"launchpad": 1, "toolkit": 1}
    assert a["badges"] == {"draft_standards": True, "uses_toolkit": True, "salesforce": False}
    assert a["works_with"] == ["ey-t"] and a["sections"]["title"] == "Display"
    assert a["changelog"][0]["version"] == "1.0.0"
    assert t["scripts"] == [
        {"name": "tool.py", "purpose": "Scan things.", "example": "python3 scripts/tool.py --path ."}
    ]
    assert t["sample_output"]["total_findings"] == 5 and len(t["sample_output"]["findings"]) == 3
    # sha matches a recomputation on the flattened copy
    assert build_registry.tree_sha(root / "skills/ey-t", t["files"]) == t["sha256"]

    assert build_downloads.main(["--root", str(root)]) == 0
    z = root / "dist/downloads/skill/codex/ey-t.zip"
    with zipfile.ZipFile(z) as f:
        names = f.namelist()
        readme = f.read("EY-AGENTS-README.txt").decode()
        assert f.getinfo(".agents/skills/ey-t/scripts/tool.py").external_attr >> 16 == 0o755
    assert ".agents/skills/ey-t/SKILL.md" in names and ".ey-agents/profile.template.yaml" in names
    assert "Codex" in readme and "ey-t (D, v1.0.0)" in readme and "{{" not in readme
    first = z.read_bytes()
    build_downloads.main(["--root", str(root)])
    assert z.read_bytes() == first  # deterministic
    assert (root / "dist/downloads/bundle/claude-code/all-p.zip").exists()
    assert (root / "dist/downloads/ey-sdlc-all-claude-code.zip").exists()

    (root / "plugins/stale").mkdir(parents=True)
    assert build_plugins.main(["--root", str(root)]) == 0
    mk = json.loads((root / ".claude-plugin/marketplace.json").read_text())
    assert mk["name"] == "ey-sdlc-agents" and [p["name"] for p in mk["plugins"]] == ["all-p"]
    assert mk["plugins"][0]["source"] == "./plugins/all-p"
    pj = json.loads((root / "plugins/all-p/.claude-plugin/plugin.json").read_text())
    assert pj["version"] == "2026.12.1" and (root / "plugins/all-p/skills/ey-a/SKILL.md").exists()
    assert not (root / "plugins/stale").exists() and not (root / "plugins/empty").exists()


def test_build_all_no_site(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    for f in ("evals/ey-a.yaml", "evals/ey-t.yaml"):
        assert (root / f).exists()
    assert build_all.main(["--root", str(root), "--no-site", "--skip-scripts"]) == 0
    assert (root / "dist/registry.json").exists()
    (root / "agents/01-p/ey-a/SKILL.md").write_text("broken")
    assert build_all.main(["--root", str(root), "--no-site", "--skip-scripts"]) == 1


def test_sections_and_invoke_help():
    s = build_registry.sections("# T\nPurpose line.\n\nmore\n## When to use\nA\n## Output\nB\n")
    assert s == {"title": "T", "purpose": "Purpose line.", "When to use": "A", "Output": "B"}
    assert "ask naturally" in build_downloads.invoke_help({"label": "X", "invoke": ""})
    assert "/ey-code-review" in build_downloads.invoke_help({"label": "X", "invoke": "/{name}"})
