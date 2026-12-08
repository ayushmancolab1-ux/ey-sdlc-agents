import validate
from sync import sync

from tests.tools.helpers import make_repo, skill_md


def run(root, strict=False):
    return validate.validate(root, strict, run_scripts=True)


def test_empty_catalogue_is_green_but_pending_in_strict(tmp_path):
    make_repo(tmp_path, [("ey-a", "01-p", "launchpad")])
    assert run(tmp_path).errors == []
    assert any("pending" in e for e in run(tmp_path, strict=True).errors)


def _good(tmp_path, desc_b="Builds widgets for screens when asked to build UI. Not for APIs (use ey-api)."):
    make_repo(tmp_path, [("ey-a", "01-p", "launchpad"), ("ey-b", "01-p", "launchpad")])
    (tmp_path / "agents/01-p/ey-a/SKILL.md").write_text(skill_md("ey-a", "01-p"))
    (tmp_path / "agents/01-p/ey-b/SKILL.md").write_text(skill_md("ey-b", "01-p", desc=desc_b))
    sync(tmp_path)


def test_valid_skills_pass(tmp_path):
    _good(tmp_path)
    r = run(tmp_path, strict=True)
    assert r.errors == [] and r.checked == 2


def test_similar_descriptions_fail(tmp_path):
    _good(tmp_path, desc_b="Reviews things for the user when asked to review. Not for writing (use ey-othe).")
    assert any("too similar" in e for e in run(tmp_path).errors)


def test_house_rule_violations(tmp_path):
    _good(tmp_path)
    p = tmp_path / "agents/01-p/ey-a/SKILL.md"
    bad = p.read_text().replace("name: ey-a", "name: ey-zz").replace("Not for", "Nope")
    bad = bad.replace("## Guardrails", "## Extra\n## Guardrails").replace('version: "1.0.0"', 'version: "1"')
    bad = bad.replace("license: Proprietary.", "license: Proprietary.\nallowed-tools: Bash")
    bad += "\n[x](references/missing.md)\n" + "\n" * 300
    p.write_text(bad)
    errs = "\n".join(run(tmp_path).errors)
    for needle in ("must equal folder", "Not for", "unexpected section", "semver", "portable subset",
                   "broken relative link", "house limit"):
        assert needle in errs, needle


def test_heading_order_and_missing(tmp_path):
    _good(tmp_path)
    p = tmp_path / "agents/01-p/ey-a/SKILL.md"
    t = p.read_text().replace("## Works with\nx\n", "").replace("## When to use\nx\n## When not to use",
                                                               "## When not to use\nx\n## When to use")
    p.write_text(t)
    errs = "\n".join(run(tmp_path).errors)
    assert "out of order" in errs and "missing section '## Works with'" in errs


def test_catalog_mismatch_and_evals(tmp_path):
    _good(tmp_path)
    (tmp_path / "agents/01-p/ey-c").mkdir()
    (tmp_path / "evals/ey-b.yaml").write_text("should_trigger: [a]\nshould_not_trigger: []\n")
    cat = tmp_path / "catalog.yaml"
    bundle = "bundles:\n  - { id: x, title: X, skills: [ey-nope], suggests: [nokit] }"
    cat.write_text(cat.read_text().replace("bundles: []", bundle))
    errs = "\n".join(run(tmp_path).errors)
    assert "no entry in catalog.yaml" in errs and "needs >= 5 should_trigger" in errs
    assert "unknown skill ey-nope" in errs and "unknown kit nokit" in errs


def test_toolkit_rules_and_secrets(tmp_path):
    make_repo(tmp_path, [("ey-t", "k", "toolkit")])
    d = tmp_path / "toolkits/k/ey-t"
    (d / "SKILL.md").write_text(skill_md("ey-t", "k", catalog="toolkit", scripts=True))
    (d / "scripts").mkdir()
    (d / "scripts" / "tool.py").write_text("import sys\nsys.exit(2)\n")
    (d / "notes.md").write_text("key " + "AKIA" + "ABCDEFGHIJKLMNOP\n")
    sync(tmp_path)
    errs = "\n".join(run(tmp_path).errors)
    assert "did not exit 0" in errs and "looks like a secret" in errs
    assert (d / "scripts" / "_ey_common.py").exists()


def test_main_exit_codes(tmp_path, capsys):
    make_repo(tmp_path, [("ey-a", "01-p", "launchpad")])
    assert validate.main(["--root", str(tmp_path)]) == 0
    assert validate.main(["--root", str(tmp_path), "--strict"]) == 1
    assert "skills checked" in capsys.readouterr().out
