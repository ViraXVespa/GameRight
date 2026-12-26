import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.ciform import (
    CoupledForm,
    HomeForm,
    detect_ci_form,
    guard_name,
)
from test_cisetup import ALL_SURFACES, FULL_TREE_FILES, job_names, make_tree, run_values






COUPLING_TOML = (
    "[[partner]]\n"
    'name = "gameright"\n'
    'url = "https://github.com/ViraXVespa/GameRight.git"\n'
    'dir = "GameRight"\n'
    'branch = "main"\n'
    'packages = ["packages/gameright-core", "packages/gameright-doc", '
    '"packages/gameright-prove"]\n'
    'venv = "~/.venvs/gameright"\n'
)


# WhatDwellsBelow's consumption shape (issue #849): the
# dists it consumes are the meta package at the partner's
# root — declared as "." — and the partner's package trees.
ROOT_FIRST_COUPLING_TOML = (
    "[[partner]]\n"
    'name = "gameright"\n'
    'url = "https://github.com/ViraXVespa/GameRight.git"\n'
    'dir = "GameRight"\n'
    'branch = "main"\n'
    'packages = [".", "packages/gameright-core", '
    '"packages/gameright-doc", "packages/gameright-prove"]\n'
    'venv = "~/.venvs/gameright"\n'
)


ROOT_FIRST_FORM = CoupledForm(
    repository="ViraXVespa/GameRight",
    branch="main",
    checkout_path=".coupling/GameRight",
    version_dist="gameright",
    python="3.12",
    packages=frozenset(
        {"gameright", "gameright-core", "gameright-doc", "gameright-prove"}
    ),
    partner_name="gameright",
)


GUARD_TOOL = (
    'GUARD_INPUTS = {\n'
    '    "roadmap": ("design/roadmap.yaml",),\n'
    '    "code_map": ("design/code-map.md",),\n'
    '    "file_cap": ("scripts/",),\n'
    "}\n"
)


COUPLED_FILES = {
    **FULL_TREE_FILES,
    "coupling.toml": COUPLING_TOML,
    "tools/coupling.py": "# the tree's coupling tool\n",
    "tools/affected_tests.py": GUARD_TOOL,
}


ROOT_FIRST_FILES = {
    **FULL_TREE_FILES,
    "coupling.toml": ROOT_FIRST_COUPLING_TOML,
    "tools/coupling.py": "# the tree's coupling tool\n",
    "tools/affected_tests.py": GUARD_TOOL,
}


FORM = CoupledForm(
    repository="ViraXVespa/GameRight",
    branch="main",
    checkout_path=".coupling/GameRight",
    version_dist="gameright-core",
    python="3.12",
    packages=frozenset({"gameright-core", "gameright-doc", "gameright-prove"}),
    partner_name="gameright",
)


GUARDS = frozenset({"roadmap", "code_map", "file_cap"})


def job_block(workflow: str, job: str) -> str:
    """One job's text in a generated workflow."""
    lines = workflow.splitlines()
    start = lines.index(f"  {job}:")
    block = []
    for line in lines[start:]:
        if block and line.startswith("  ") and not line.startswith("   "):
            break
        block.append(line)
    return "\n".join(block)


ALL_TOOLSETS = frozenset(
    {"gameright-core", "gameright-doc", "gameright-prove", "gameright-godot"}
)


def form_with(packages) -> CoupledForm:
    """A coupled form consuming exactly ``packages``."""
    return CoupledForm(
        repository="ViraXVespa/GameRight",
        branch="main",
        checkout_path=".coupling/GameRight",
        version_dist="gameright-core",
        python="3.12",
        packages=frozenset(packages),
        partner_name="gameright",
    )


# DepthDriver's consumption shape (DD #2199): the six generic
# toolsets, gameright-godot not among them — the declaration
# whose generated script-cap job stood red from its first run.
def _git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


class GitTree:
    """A fixture repo on branch main, pushed to a bare remote.

    Moved here from the retired auto-render run's tests
    (issue #1308): the verify read's coupled-skip test is
    the rig's surviving consumer — the read judges a
    committed tree, so its fixtures are committed trees.
    """

    def __init__(self, files):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.work = base / "work"
        self.remote = base / "remote.git"
        self.work.mkdir()
        _git(self.work, "init", "-b", "main")
        for rel, text in files.items():
            path = self.work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        _git(self.work, "add", "-A")
        _git(
            self.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Start",
        )
        _git(base, "init", "--bare", "-b", "main", str(self.remote))
        _git(self.work, "remote", "add", "origin", str(self.remote))
        _git(self.work, "push", "origin", "main")

    def close(self):
        self._tmp.cleanup()

    def remote_count(self):
        return int(_git(self.remote, "rev-list", "--count", "main"))


DD_COUPLING_TOML = (
    "[[partner]]\n"
    'name = "gameright"\n'
    'url = "https://github.com/ViraXVespa/GameRight.git"\n'
    'dir = "GameRight"\n'
    'branch = "main"\n'
    'packages = ["packages/gameright-core", "packages/gameright-look", '
    '"packages/gameright-prove", "packages/gameright-doc", '
    '"packages/gameright-media", "packages/gameright-img"]\n'
    'venv = "~/.venvs/gameright"\n'
    '\n[ci]\npython = "3.13"\n'
)


DD_FILES = {
    **FULL_TREE_FILES,
    "coupling.toml": DD_COUPLING_TOML,
    "tools/coupling.py": "# the tree's coupling tool\n",
}
