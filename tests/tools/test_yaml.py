import pytest
import yaml
from _ey_common import YamlError, parse_yaml, split_frontmatter

from tests.conftest import ROOT

CASES = [
    "a: 1\nb: two\nc: true\nd: null\ne: 1.5\nf: '1.0'\n",
    "list:\n  - a\n  - b # comment\n- x: 1\n" if False else "list:\n  - a\n  - b # comment\n",
    "seq:\n- name: x\n  v: [1, 2, {k: v}]\n- name: y\n",
    "desc: >-\n  folded line one\n  line two\n\n  para two\nnext: 2\n",
    "lit: |\n  keep\n    indent\nend: x\n",
    'q: "tab\\tquote\\" \\u00e9"\nr: \'it\'\'s\'\n',
    "flow: { a: \"x, y\", b: [p, q], c: {} , d: [] }\n",
    "nested:\n  inner:\n    - 1\n    -\n      k: v\n",
    "url: https://example.com/a#b\nk: v # c\n",
]


@pytest.mark.parametrize("text", CASES)
def test_matches_pyyaml(text):
    assert parse_yaml(text) == yaml.safe_load(text)


def test_repo_yaml_files_match_pyyaml():
    files = [ROOT / "catalog.yaml", ROOT / "shared/templates/profile.yaml", *sorted((ROOT / "evals").glob("*.yaml"))]
    for f in files:
        t = f.read_text(encoding="utf-8")
        assert parse_yaml(t) == yaml.safe_load(t), f


@pytest.mark.parametrize("text", ["a: &x 1\n", "a: *x\n", "a: !tag 1\n", "a: 1\na: 2\n", "a:\n\tb: 1\n",
                                  "a: 'open\n", "a: [1, 2\n", "  a: 1\n", "a: 1\n b: 2\n",
                                  "a: |x\n", "just text\nmore: 1\n"])
def test_rejects_outside_subset(text):
    with pytest.raises(YamlError):
        parse_yaml(text)


def test_frontmatter():
    meta, body = split_frontmatter("---\nname: x\n---\n# Body\n")
    assert meta == {"name": "x"} and body == "# Body\n"
    for bad in ("no fm", "---\nname: x\n", "---\n- a\n---\n"):
        with pytest.raises(YamlError):
            split_frontmatter(bad)


def test_empty_and_doc_marker():
    assert parse_yaml("") is None
    assert parse_yaml("---\na: 1\n") == {"a": 1}
