"""The extracted gameright-core package (packages/gameright-core).

The behavioural check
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
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-core"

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
