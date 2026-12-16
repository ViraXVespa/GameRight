"""The extracted gameright-core package (packages/gameright-core).

Layout checks are stdlib-only and always run. The behavioural check
runs core's machinery in a subprocess with only the package on the
path: the registry, contract, generation, deps, and changelog modules
must import and work without wdbtools — core is the foundation every
toolset stands on, so it may not reach back into the tools package at
import time. (Toolset definitions reach the registry only through the
``gameright.commands`` entry point — see
gameright.core.registry.load_registry — never by core importing them.)
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-core"
MODULES = (
    "__init__", "changelog", "cli", "contract", "deps", "found",
    "generate", "registry", "session",
)
MOVED_FROM_WDBTOOLS = (
    "changelog", "cli", "contract", "deps", "generate", "registry", "session",
)

STANDALONE_SCRIPT = r"""
import sys

from gameright.core import contract, deps, found, generate, session
from gameright.core.registry import Command, Registry

assert "wdbtools" not in sys.modules, "core imported wdbtools at import time"

assert found.parse_routes("a:\n  b: 1\n") == {"a": {"b": "1"}}
assert session.parse_index("20261207-062007\tFAIL\tf.txt\tnote\n") == [
    ("20261207-062007", "FAIL", "f.txt", "note")
]

registry = Registry()
registry.register(
    Command("about", "look", "Describe the group.", "some.module:about")
)
tools = generate.mcp_tools(registry)
assert [tool["name"] for tool in tools] == ["gameright_look", "gameright_server"], tools
assert tools[0]["inputSchema"]["properties"]["op"]["enum"] == ["about"], tools
catalog = generate.catalog_md(registry)
assert "gameright look about" in catalog or "look" in catalog

assert contract.format_result("PASS", files=2) == "RESULT PASS files=2"

manifest = deps.parse_manifest(
    '[git]\nkind = "program"\nrequired = true\nfind = ["git"]\n'
    'needed_by = "everything"\nget = "Install git."\n'
)
assert [dep.name for dep in manifest] == ["git"]

from gameright.core import changelog

entry = changelog.parse_entry(
    "0.1.1-core.md", "bump: patch\nship: no\nkind: changed\n\nCore moves.\n"
)
assert entry.bump == "patch" and not entry.ship

print("STANDALONE OK")
"""


class PackageLayout(unittest.TestCase):
    def test_package_files_exist(self):
        for rel in ("pyproject.toml", "README.md", "src/gameright/core/__init__.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        for mod in MODULES:
            self.assertTrue((PKG / "src" / "gameright" / "core" / f"{mod}.py").is_file(), mod)

    def test_namespace_package_has_no_init(self):
        # gameright is a PEP 420 namespace so toolsets can install
        # side by side under it; only gameright.core is a package.
        self.assertFalse((PKG / "src" / "gameright" / "__init__.py").exists())

    def test_pyproject_is_stdlib_only(self):
        text = (PKG / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('name = "gameright-core"', text)
        # The unified version line: core's version is whatever the
        # root's is — never a literal pinned here (agreement across
        # every version file is the lockstep test in core's suite).
        root_version = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]["version"]
        self.assertEqual(tomllib.loads(text)["project"]["version"], root_version)
        self.assertIn("dependencies = []", text)

    def test_modules_moved_not_copied(self):
        for mod in MOVED_FROM_WDBTOOLS:
            self.assertFalse(
                (ROOT / "src" / "wdbtools" / f"{mod}.py").exists(),
                f"src/wdbtools/{mod}.py still exists — move, don't copy",
            )


class StandaloneCore(unittest.TestCase):
    def test_core_machinery_runs_without_wdbtools(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", STANDALONE_SCRIPT],
                env={
                    "PYTHONPATH": str(PKG / "src"),
                    "PATH": "/usr/bin:/bin",
                },
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("STANDALONE OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
