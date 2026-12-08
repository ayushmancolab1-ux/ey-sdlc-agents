"""Helpers for toolkit script tests: import a script by skill name and build fake secrets at runtime."""
import contextlib
import importlib.util
import io
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import ROOT

SAMPLES = ROOT / "tests" / "sample-repos"


def script_path(skill: str, script: str) -> Path:
    for p in ROOT.glob(f"toolkits/*/{skill}/scripts/{script}"):
        return p
    raise FileNotFoundError(f"{skill}/{script}")


def load_script(skill: str, script: str):
    """Import a toolkit script as a module (its folder goes on sys.path, like at runtime)."""
    path = script_path(skill, script)
    sys.path.insert(0, str(path.parent))
    for mod in [m for m in sys.modules if m.startswith("_ey_")]:
        del sys.modules[mod]
    spec = importlib.util.spec_from_file_location(f"{skill.replace('-', '_')}_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.path.remove(str(path.parent))
    return mod


def run_cli(skill: str, script: str, *args, cwd=None):
    """Run the script as a subprocess, exactly as an agent would."""
    return subprocess.run([sys.executable, str(script_path(skill, script)), *map(str, args)],
                          capture_output=True, text=True, cwd=cwd, timeout=120)


def call(mod, *args):
    """Run a script's main() in-process (measured by coverage); same result shape as run_cli."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = mod.main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return subprocess.CompletedProcess(args, code, out.getvalue(), err.getvalue())


def git_init(path: Path) -> None:
    for cmd in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.invalid"],
                ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
        subprocess.run(["git", *cmd], cwd=path, check=True)


def git_commit(path: Path, msg: str) -> None:
    subprocess.run(["git", "add", "-A"], cwd=path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", msg], cwd=path, check=True)


@pytest.fixture
def deterministic(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
