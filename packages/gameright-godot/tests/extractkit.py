from __future__ import annotations
import tempfile
import unittest
from pathlib import Path
import fixtures
from godot_qa import dupes, dupes_gate, extract


def _row(root: Path, kind: str) -> dict:
    return next(r for r in dupes.find(root) if r["kind"] == kind)


class ExtractTree(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = fixtures.dupes_tree(Path(self._tmp.name))
        fixtures.write(
            self.root,
            "scripts/owner.gd",
            "extends RefCounted\n\nstatic func host() -> void:\n\tpass\n",
        )
        # The near group (score 15) clears the default gate bar;
        # the exact group (score 5) stands under it.
        self.near = _row(self.root, "near")
        self.exact = _row(self.root, "exact")

    def tearDown(self):
        self._tmp.cleanup()

    def write_data(self, rel: str, text: str) -> None:
        fixtures.write(self.root, rel, text)
