"""Context command tests: packet assembly, budgets, and degradation."""
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.core.found import RootRefusal
from gameright.look.context import MAX_PACKET_BYTES, _default_root, build_packet
from gameright.core.registry import load_registry


def make_tree(root: Path) -> Path:
    """A small tree with one matching entry in every declared source."""
    design = root / "design"
    design.mkdir(parents=True)
    (design / "routes.yaml").write_text(
        "combat:\n"
        "  melee:\n"
        "    entry: combat/melee.gd\n"
        "    summary: Melee combat resolution and hit rolls\n"
        "inventory:\n"
        "  bag:\n"
        "    entry: inventory/bag.gd\n",
        encoding="utf-8",
    )
    (design / "codemap.md").write_text(
        "# Codemap\n"
        "\n"
        "| ID | Area | Notes |\n"
        "| CM-combat-melee | combat | Melee combat resolution rows |\n"
        "| CM-inventory-bag | inventory | Bag storage |\n",
        encoding="utf-8",
    )
    (design / "combat.md").write_text(
        "# Combat\n"
        "\n"
        "Melee combat resolves attacks with hit rolls and stamina.\n"
        "\n"
        "## Weapons\n"
        "\n"
        "Swords, axes, and spears.\n",
        encoding="utf-8",
    )
    (root / "combat_guide.txt").write_text("field notes\n", encoding="utf-8")
    return root


def make_big_tree(root: Path) -> Path:
    """A tree whose packet for 'combat' runs well past the stdout budget."""
    design = root / "design"
    design.mkdir(parents=True)
    sections = []
    for i in range(8):
        sections.append(f"# Combat section {i}")
        sections.extend(f"combat filler line {i} {j}" for j in range(9))
    (design / "combat.md").write_text("\n".join(sections) + "\n", encoding="utf-8")
    return root


class PacketTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name) / "tree")
        self.registry = load_registry()

    def test_packet_gathers_every_source_kind(self):
        packet = build_packet(self.root, "combat", self.registry)
        joined = "\n".join(packet.lines)
        self.assertEqual(packet.lines[0], "# Context packet: combat")
        # Routes: the matching entry, with its ancestors available.
        self.assertIn("Melee combat resolution and hit rolls", joined)
        # Codemap: the matching row.
        self.assertIn("CM-combat-melee", joined)
        # Docs: an excerpt from the design doc's matching section.
        self.assertIn("hit rolls and stamina", joined)
        # Files: the file whose name contains the keyword.
        self.assertIn("combat_guide.txt", joined)
        self.assertGreaterEqual(packet.matches, 4)

    def test_sources_are_named_found_and_missing(self):
        packet = build_packet(self.root, "combat", self.registry)
        self.assertIn("design/routes.yaml", packet.found)
        self.assertIn("design/codemap.md", packet.found)
        self.assertIn("generated/catalog.md", packet.missing)
        self.assertIn("README.md", packet.missing)
        joined = "\n".join(packet.lines)
        self.assertIn("sources read:", joined)
        self.assertIn("sources missing:", joined)

    def test_packet_stays_inside_the_size_cap(self):
        big = make_big_tree(Path(self._tmp.name) / "big")
        packet = build_packet(big, "combat", self.registry)
        size = sum(len(line.encode("utf-8")) + 1 for line in packet.lines)
        self.assertLessEqual(size, MAX_PACKET_BYTES)
        self.assertGreater(len(packet.lines), 30)  # the fixture really is big

    def test_unknown_target_degrades_to_plain_words(self):
        packet = build_packet(self.root, "zzzqqq", self.registry)
        self.assertEqual(packet.matches, 0)
        joined = "\n".join(packet.lines)
        self.assertIn('No matches for "zzzqqq"', joined)
        self.assertIn("Searched:", joined)
        self.assertIn("Missing sources:", joined)
        self.assertIn("Try a single distinctive word", joined)

    def test_missing_root_degrades_without_crashing(self):
        packet = build_packet(
            Path(self._tmp.name) / "does-not-exist", "combat", self.registry
        )
        self.assertEqual(packet.matches, 0)
        joined = "\n".join(packet.lines)
        self.assertIn("Root not found:", joined)
        self.assertIn("No matches", joined)
        self.assertIn("design/routes.yaml", packet.missing)

    def test_missing_root_disclosed_when_target_matches_commands(self):
        # Issue #554: the disclosure used to ride only on the
        # zero-match path, so a target matching registry commands
        # produced a packet indistinguishable from a bare tree's.
        missing = Path(self._tmp.name) / "does-not-exist"
        packet = build_packet(missing, "changelog", self.registry)
        self.assertGreater(packet.matches, 0)
        self.assertEqual(packet.found, [])
        joined = "\n".join(packet.lines)
        disclosure = f"Root not found: {missing} is not a directory."
        self.assertIn(disclosure, joined)
        self.assertEqual(joined.count("Root not found:"), 1)
        # The disclosure is in the header block, ahead of the matches.
        self.assertLess(
            packet.lines.index(disclosure), packet.lines.index("## Commands")
        )

    def test_missing_root_disclosed_for_empty_target(self):
        missing = Path(self._tmp.name) / "does-not-exist"
        packet = build_packet(missing, "", self.registry)
        self.assertIn(
            f"Root not found: {missing} is not a directory.",
            "\n".join(packet.lines),
        )

    def test_existing_bare_root_with_matching_target_names_no_root_error(self):
        # An existing directory that is not a project keeps its
        # standing behaviour on the matched path too: sources read
        # as none, missing named, and no root error — the directory
        # exists, so "Root not found" would be a false claim.
        empty = Path(self._tmp.name) / "empty"
        empty.mkdir()
        packet = build_packet(empty, "changelog", self.registry)
        self.assertGreater(packet.matches, 0)
        joined = "\n".join(packet.lines)
        self.assertNotIn("Root not found:", joined)
        self.assertIn("sources read: none", joined)

    def test_empty_root_degrades_without_crashing(self):
        empty = Path(self._tmp.name) / "empty"
        empty.mkdir()
        packet = build_packet(empty, "combat", self.registry)
        self.assertEqual(packet.matches, 0)
        self.assertEqual(packet.found, [])
        self.assertIn("No matches", "\n".join(packet.lines))


class CliBudgetTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_big_tree(Path(self._tmp.name) / "tree")
        self.log_root = Path(self._tmp.name) / "_logs"

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.log_root)
        return code, stream.getvalue()

    def test_oversized_packet_is_budgeted_and_overflow_is_kept(self):
        code, output = self.run_cli(
            ["look", "context", "combat", "--root", str(self.root)]
        )
        self.assertEqual(code, 0)
        lines = output.splitlines()
        self.assertTrue(lines[-1].startswith("RESULT INFO"))
        self.assertIn("matches=", lines[-1])
        note_index = next(
            i for i, line in enumerate(lines) if "line(s) omitted" in line
        )
        kept = lines[:note_index]
        # The contract budget: at most 30 body lines and 8192 body bytes
        # reach stdout; the note and the RESULT line sit outside it.
        self.assertLessEqual(len(kept), 30)
        self.assertLessEqual(
            sum(len(line.encode("utf-8")) + 1 for line in kept), 8192
        )
        # The detail file holds the full packet, omitted tail included.
        details = list((self.log_root / "look-context").glob("*.txt"))
        self.assertEqual(len(details), 1)
        detail_lines = details[0].read_text(encoding="utf-8").splitlines()
        self.assertGreater(len(detail_lines), 30)
        self.assertIn("combat filler line 4 8", detail_lines)
        self.assertNotIn("combat filler line 4 8", kept)

    def test_missing_root_disclosed_via_cli_from_inside_a_tree(self):
        # Issue #554's reproduction at the CLI face: run from inside
        # a real tree (whose content a silently-ignored --root would
        # leak) with a matching target and a nonexistent --root. The
        # packet must say the root does not exist and carry none of
        # the surrounding tree's content.
        tree = make_tree(Path(self._tmp.name) / "leaktree")
        missing = Path(self._tmp.name) / "definitely-not-a-tree-xyz"
        cwd = os.getcwd()
        os.chdir(tree)
        try:
            code, output = self.run_cli(
                ["look", "context", "changelog", "--root", str(missing)]
            )
        finally:
            os.chdir(cwd)
        self.assertEqual(code, 0)
        self.assertIn(f"Root not found: {missing} is not a directory.", output)
        self.assertIn("sources read: none", output)
        self.assertNotIn("Melee combat resolution", output)
        self.assertNotIn("CM-combat-melee", output)
        self.assertTrue(output.splitlines()[-1].startswith("RESULT INFO"))

    def test_unknown_target_via_cli_is_info_and_exit_zero(self):
        code, output = self.run_cli(
            ["look", "context", "zzzqqq", "--root", str(self.root)]
        )
        self.assertEqual(code, 0)
        self.assertIn("No matches", output)
        self.assertTrue(output.splitlines()[-1].startswith("RESULT INFO"))


class DefaultRootTests(unittest.TestCase):
    """look context's default root is the shared marker walk now
    (issue #137): this handler used to keep a private copy of the
    old rule — walk up from the code's file, else a counted parent —
    which invented a pip install's site-packages as the tree."""

    def setUp(self):
        self._cwd = os.getcwd()
        self.addCleanup(os.chdir, self._cwd)

    def test_resolves_the_tree_the_working_directory_stands_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "tree"
            (tree / "design").mkdir(parents=True)
            nested = tree / "scripts" / "ui"
            nested.mkdir(parents=True)
            os.chdir(nested)
            self.assertEqual(_default_root(), tree.resolve())

    def test_refuses_outside_any_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            with self.assertRaises(RootRefusal):
                _default_root()


if __name__ == "__main__":
    unittest.main()
