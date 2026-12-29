"""Prove static-check tests, generic half: builders, failure cases,
degradation, dispatch.

The Godot half's tests (script-cap, the runtime gates, the godot-qa
bridges) stay in the root distribution's prove tests and
the gates tests until step 5, mirroring the split."""
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli, generate
from gameright.core.found import Found, RootRefusal
from gameright.core.registry import GROUP_NAMES, Arg, Command, Registry, load_registry
from gameright.prove.prove import (
    DEFAULT_PROVE_RULES,
    PROVE_CHECK_NAMES,
    PROVE_RULES_FILE,
    catalogs,
    catalogs_check,
    contracts_check,
    discover_selftests,
    docs_size,
    file_cap,
    load_graph,
    prove_diff,
    prove_ruleset,
    selftests_run,
)
from gameright.prove.ruleset import gate_off, gate_off_by, measured_not_blocking


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job).

    The catalogs tests below assert that references to other
    groups' commands are checked — and can fail. With only this
    package installed those groups do not exist for the check to
    see, so the tests skip there (the step-7 independence legs)
    and run in the full-install job.
    """
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


def make_git_repo(root: Path) -> Path:
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, ".gitignore", "__pycache__/\n")
    return root


def stub_godot_toolset(testcase, *, script_cap=None, gd_load=None) -> None:
    """Install a fake ``gameright.godot`` toolset in sys.modules.

    The umbrella's optional-import seam is exercised by standing in
    for the real toolset (gameright-godot, landed in step 5) so the
    umbrella's routing is tested without a Godot binary. The stubs
    are removed again when the test ends."""
    pkg = types.ModuleType("gameright.godot")
    pkg.__path__ = []
    prove_mod = types.ModuleType("gameright.godot.prove")
    if script_cap is not None:
        prove_mod.script_cap = script_cap
    gates_mod = types.ModuleType("gameright.godot.gates")
    if gd_load is not None:
        gates_mod.gd_load = gd_load
    names = ("gameright.godot", "gameright.godot.prove", "gameright.godot.gates")
    saved = {name: sys.modules.get(name) for name in names}
    sys.modules["gameright.godot"] = pkg
    sys.modules["gameright.godot.prove"] = prove_mod
    sys.modules["gameright.godot.gates"] = gates_mod

    def restore() -> None:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    testcase.addCleanup(restore)


def block_godot_toolset(testcase) -> None:
    """Simulate a gameright-prove install without gameright-godot.

    Since step 5 the real toolset is installed alongside in the full
    test environment, so absence is simulated by shadowing its
    modules with None (an import then raises ImportError, exactly
    what the umbrella's seam treats as "not installed"). Restored
    when the test ends."""
    names = ("gameright.godot", "gameright.godot.prove", "gameright.godot.gates")
    saved = {name: sys.modules.get(name) for name in names}
    for name in names:
        sys.modules[name] = None

    def restore() -> None:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    testcase.addCleanup(restore)


class ProveRulesetTestsBase(unittest.TestCase):
    """The umbrella under a tree's own prove ruleset (issue #277):
    design/prove_rules.yaml as per-repo data — selection overrides,
    failure classes, plain-words refusals — over the default ruleset
    a tree without the file has always run."""
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_git_repo(Path(self._tmp.name))
        write(self.root, "design/routes.yaml", "code_roots: [scripts]\n")
        write(self.root, "scripts/base.py", "x = 1\n")
        write(
            self.root,
            "README.md",
            "# Tree\n\nDocs invoke `gameright prove catalogs` here.\n",
        )
        write(self.root, "generated/catalog.md", "placeholder\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")
        # The change set: a .py edit (file-cap, selftests, and the
        # tools-shaped pair) and a doc edit naming a command that
        # does not exist (catalogs FAILs on the reference).
        write(self.root, "scripts/base.py", "x = 2\n")
        write(
            self.root,
            "README.md",
            "# Tree\n\nDocs invoke `gameright prove nosuchcheck` here.\n",
        )
    def _rules(self, text: str) -> None:
        write(self.root, PROVE_RULES_FILE, text)


class DocsSizeTestsBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
    TIERS = (("guide", 12_000, ("docs/*.md",)),)
    def _save_docs_baseline(self, **kwargs) -> None:
        found = docs_size(
            self.root,
            tiers=self.TIERS,
            save_baseline="design/docs-baseline.json",
            **kwargs,
        )
        self.assertEqual(found.status, "PASS", found.lines)










from provetreekit import *  # noqa: F401,F403
from provetreekit import _full_surface, requires_full_surface  # noqa: F401


from provebasekit import *  # noqa: F401,F403
