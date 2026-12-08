"""Build a minimal fake repo for tool tests."""
import shutil
import textwrap
from pathlib import Path

from tests.conftest import ROOT

GOOD_DESC = "Reviews things for the user when asked to review. Not for writing (use ey-other)."


def skill_md(name, group, catalog="launchpad", desc=GOOD_DESC, extra_sections="", scripts=False):
    gkey = "kit" if catalog == "toolkit" else "phase"
    comp = 'compatibility: "Requires Python 3.10+"\n' if catalog == "toolkit" else ""
    sc = "## Scripts\nRun it.\n\n" if scripts else ""
    return textwrap.dedent(f"""\
        ---
        name: {name}
        description: "{desc}"
        license: Proprietary.
        {comp}metadata:
          version: "1.0.0"
          catalog: "{catalog}"
          {gkey}: "{group}"
        ---

        # Display
        Purpose.

        ## When to use
        x
        ## When not to use
        x
        ## Before you start
        ## Workflow
        x
        {sc}## Output
        x
        {extra_sections}## Guardrails
        x
        ## Works with
        x
        """).replace("        ", "")


def make_repo(tmp: Path, skills):
    """skills: list of (name, group, catalog). Writes catalog.yaml, shared/, folders, evals."""
    shutil.copytree(ROOT / "shared", tmp / "shared")
    phases = sorted({g for _, g, c in skills if c == "launchpad"} | {"00-x"})
    kits = sorted({g for _, g, c in skills if c == "toolkit"} | {"k"})
    lines = ["prefix: ey-", 'repo: { github: "ORG/repo" }', "phases:"]
    lines += [f'  - {{ id: "{p}", title: "P" }}' for p in phases]
    lines += ["kits:"] + [f"  - {{ id: {k}, title: K }}" for k in kits]
    lines += ["skills:"]
    for n, g, c in skills:
        key = "kit" if c == "toolkit" else "phase"
        lines.append(f'  - {{ name: {n}, display: D, card: C, icon: i, order: 1, {key}: "{g}" }}')
    lines += ["bundles: []"]
    (tmp / "catalog.yaml").write_text("\n".join(lines) + "\n")
    (tmp / "evals").mkdir()
    for n, g, c in skills:
        top = "toolkits" if c == "toolkit" else "agents"
        d = tmp / top / g / n
        d.mkdir(parents=True)
        (tmp / "evals" / f"{n}.yaml").write_text(
            "should_trigger: [a, b, c, d, e]\nshould_not_trigger: [a, b, c, d, e]\n")
    return tmp
