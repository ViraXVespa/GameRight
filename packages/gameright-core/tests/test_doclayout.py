"""The documentation folder layout resolver."""
import tempfile
import unittest
from pathlib import Path

from gameright.core import doclayout


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_empty_tree_takes_the_default_container(self):
        self.assertEqual(doclayout.doc_rel(self.root, "design", "routes.yaml"), "documentation/design/routes.yaml")
        self.assertEqual(doclayout.doc_rel(self.root, "state"), "documentation/state")
        self.assertEqual(doclayout.doc_rel(self.root, "docs"), "docs")

    def test_top_level_design_is_detected_and_kept(self):
        (self.root / "design").mkdir()
        self.assertEqual(doclayout.doc_rel(self.root, "protocol", "worker.md"), "protocol/worker.md")
        self.assertEqual(doclayout.tree_rel(self.root, "design/routes.yaml"), "design/routes.yaml")

    def test_documentation_container_is_detected(self):
        (self.root / "documentation" / "protocol").mkdir(parents=True)
        self.assertEqual(doclayout.doc_path(self.root, "design"), self.root / "documentation" / "design")

    def test_declared_container_wins_over_detection(self):
        (self.root / "design").mkdir()
        (self.root / "design" / "routes.yaml").write_text(
            "version: 1\n\ndocumentation:\n  container: documentation\n", encoding="utf-8"
        )
        self.assertEqual(doclayout.doc_rel(self.root, "design"), "documentation/design")

    def test_declared_folder_names(self):
        (self.root / "design").mkdir()
        (self.root / "design" / "routes.yaml").write_text(
            'version: 1\n\ndocumentation:\n  container: ""\n  state: status\n', encoding="utf-8"
        )
        self.assertEqual(doclayout.doc_rel(self.root, "state", "README.md"), "status/README.md")

    def test_relocate_text_rewrites_only_path_mentions(self):
        text = "see `protocol/worker.md` and design/routes.yaml, not mydesign/x or a/design/y"
        (self.root / "design").mkdir()
        self.assertEqual(doclayout.relocate_text(self.root, text), text)
        (self.root / "documentation" / "design").mkdir(parents=True)
        self.assertEqual(
            doclayout.relocate_text(self.root, text),
            "see `documentation/protocol/worker.md` and documentation/design/routes.yaml, not mydesign/x or a/design/y",
        )

    def test_canonical_round_trip(self):
        (self.root / "documentation" / "design").mkdir(parents=True)
        rel = doclayout.relocate_rel(self.root, "design/tasks/a.md")
        self.assertEqual(rel, "documentation/design/tasks/a.md")
        self.assertEqual(doclayout.canonical_rel(self.root, rel), "design/tasks/a.md")
        self.assertTrue(doclayout.under(self.root, rel, "design/tasks/"))


if __name__ == "__main__":
    unittest.main()
