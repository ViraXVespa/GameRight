"""The code-map rows composition (GR #2493, census stage 11):
the head plus its per-system fragments compose the one rows
text every reader reads; the refusals stand in plain words."""
import tempfile
import unittest
from pathlib import Path

from gameright.core.found.codemaprows import (
    codemap_rows_files,
    compose_rows_fragments,
    read_codemap_rows,
    row_slug,
)

HEAD = """# Code map — the authored rows

| System | Live files |
| --- | --- |
"""

ROW_A = "| adapters — the demo's adapters | `scripts/a.gd` |\n"
ROW_B = "| look summary — look: the summary | `scripts/b.gd` |\n"


class SlugTests(unittest.TestCase):
    def test_slug_rule(self):
        self.assertEqual(row_slug("adapters — the demo's adapters"), "adapters")
        self.assertEqual(row_slug("look summary — look: x"), "look-summary")
        self.assertEqual(
            row_slug("gameright-core — the shared base"), "gameright-core"
        )
        self.assertEqual(row_slug("status pr-verify — x"), "status-pr-verify")


class ComposeTests(unittest.TestCase):
    def test_composes_in_fragment_order(self):
        text, problem = compose_rows_fragments(
            HEAD, [("adapters", ROW_A), ("look-summary", ROW_B)]
        )
        self.assertEqual(problem, "")
        self.assertTrue(text.startswith(HEAD))
        self.assertIn(ROW_A.strip(), text)
        self.assertLess(text.index("adapters"), text.index("look summary"))

    def test_no_fragments_is_the_head_whole(self):
        text, problem = compose_rows_fragments(HEAD + ROW_A, [])
        self.assertEqual((text, problem), (HEAD + ROW_A, ""))

    def test_row_in_head_beside_fragments_refused(self):
        _text, problem = compose_rows_fragments(
            HEAD + ROW_A, [("look-summary", ROW_B)]
        )
        self.assertIn("exactly one place", problem)

    def test_fragment_without_a_row_refused(self):
        _text, problem = compose_rows_fragments(
            HEAD, [("adapters", "# just a note\n")]
        )
        self.assertIn("carries no row", problem)

    def test_fragment_with_two_rows_refused(self):
        _text, problem = compose_rows_fragments(
            HEAD, [("adapters", ROW_A + ROW_B)]
        )
        self.assertIn("exactly one", problem)

    def test_wrong_systems_fragment_refused(self):
        _text, problem = compose_rows_fragments(
            HEAD, [("look-summary", ROW_A)]
        )
        self.assertIn("carries the row for", problem)

    def test_system_declared_twice_refused(self):
        _text, problem = compose_rows_fragments(
            HEAD, [("adapters", ROW_A), ("adapters", ROW_A)]
        )
        self.assertIn("declared by two fragments", problem)


class DiskReadTests(unittest.TestCase):
    def _tree(self) -> Path:
        root = Path(tempfile.mkdtemp())
        design = root / "design"
        design.mkdir()
        (design / "code-map-rows.md").write_text(HEAD, encoding="utf-8")
        return root

    def test_absent_head_is_absence_not_refusal(self):
        root = Path(tempfile.mkdtemp())
        self.assertEqual(read_codemap_rows(root), (None, ""))

    def test_drop_in_fragment_composes(self):
        root = self._tree()
        frag_dir = root / "design" / "code-map-rows.d"
        frag_dir.mkdir()
        (frag_dir / "adapters.md").write_text(ROW_A, encoding="utf-8")
        text, problem = read_codemap_rows(root)
        self.assertEqual(problem, "")
        self.assertIn("adapters", text)
        self.assertEqual(
            [p.name for p in codemap_rows_files(root)],
            ["code-map-rows.md", "adapters.md"],
        )


if __name__ == "__main__":
    unittest.main()
