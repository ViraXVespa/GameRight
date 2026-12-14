"""Context root-disclosure tests (issue #554): a nonexistent --root
is named in the packet header on every path, matched or not."""
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.core.registry import load_registry
from gameright.look.context import build_packet
from test_context import make_tree


class MissingRootPacketTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.missing = Path(self._tmp.name) / "does-not-exist"
        self.registry = load_registry()

    def test_disclosed_when_target_matches_commands(self):
        # The disclosure used to ride only on the zero-match path,
        # so a matched packet read like a bare tree's honest answer.
        packet = build_packet(self.missing, "changelog", self.registry)
        self.assertGreater(packet.matches, 0)
        self.assertEqual(packet.found, [])
        joined = "\n".join(packet.lines)
        disclosure = f"Root not found: {self.missing} is not a directory."
        self.assertIn(disclosure, joined)
        self.assertEqual(joined.count("Root not found:"), 1)
        # In the header block, ahead of the matched sections.
        self.assertLess(packet.lines.index(disclosure),
                        packet.lines.index("## Commands"))

    def test_disclosed_for_empty_target(self):
        packet = build_packet(self.missing, "", self.registry)
        self.assertIn(f"Root not found: {self.missing} is not a directory.",
                      "\n".join(packet.lines))

    def test_existing_bare_root_names_no_root_error(self):
        # An existing non-project directory keeps its standing
        # behaviour on the matched path: no root error (it exists).
        empty = Path(self._tmp.name) / "empty"
        empty.mkdir()
        packet = build_packet(empty, "changelog", self.registry)
        self.assertGreater(packet.matches, 0)
        joined = "\n".join(packet.lines)
        self.assertNotIn("Root not found:", joined)
        self.assertIn("sources read: none", joined)


class MissingRootCliTests(unittest.TestCase):
    def test_disclosed_via_cli_from_inside_a_tree(self):
        # The issue's reproduction at the CLI face: from inside a
        # real tree, a matching target and a nonexistent --root —
        # the packet names the missing root, leaks no tree content.
        with tempfile.TemporaryDirectory() as tmp:
            tree = make_tree(Path(tmp) / "leaktree")
            missing = Path(tmp) / "definitely-not-a-tree-xyz"
            stream = io.StringIO()
            cwd = os.getcwd()
            os.chdir(tree)
            try:
                code = cli.main(
                    ["look", "context", "changelog", "--root", str(missing)],
                    stream=stream,
                    log_root=Path(tmp) / "_logs",
                )
            finally:
                os.chdir(cwd)
            output = stream.getvalue()
        self.assertEqual(code, 0)
        self.assertIn(f"Root not found: {missing} is not a directory.", output)
        self.assertIn("sources read: none", output)
        self.assertNotIn("Melee combat resolution", output)
        self.assertNotIn("CM-combat-melee", output)
        self.assertTrue(output.splitlines()[-1].startswith("RESULT INFO"))


if __name__ == "__main__":
    unittest.main()
