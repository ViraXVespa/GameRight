"""The extracted gameright-doc package (packages/gameright-doc).

The behavioural check
runs the doc toolset's modules in a subprocess with only gameright-doc
and gameright-core on the path: the doc group must import and work
without wdbtools — a toolset distribution stands on core alone, never
back on the root distribution it was extracted from. (Its commands
reach the registry only through the ``gameright.commands`` entry
point — see gameright.doc.definitions — never by core importing it.)
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-doc"
CORE = ROOT / "packages" / "gameright-core"

STANDALONE_SCRIPT = r"""
import sys

from gameright.core.registry import Registry
from gameright.doc import definitions, docio, patch, prune, roadmap, scaffold, tasks, tunables
from gameright.doc import codemap

assert "wdbtools" not in sys.modules, "gameright-doc imported wdbtools at import time"

registry = Registry()
definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
assert ids == [
    "doc about", "doc code-map", "doc drift", "doc new", "doc patch", "doc prune",
    "doc roadmap", "doc task", "doc tunable",
], ids

tf = docio.TextFile(text="a\nb\n", eol="\r\n", bom=False)
assert docio.render("x\ny\n", eol=tf.eol, bom=tf.bom) == b"x\r\ny\r\n"

print("STANDALONE OK")
"""


class StandaloneDoc(unittest.TestCase):
    def test_doc_toolset_runs_without_wdbtools(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", STANDALONE_SCRIPT],
                env={
                    "PYTHONPATH": f"{PKG / 'src'}:{CORE / 'src'}",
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
