"""Tests for the starter's language scaffold carriage
(issue #1361): a language whose generalized articles a
toolset carries is laid down with the articles as its body;
every other language keeps the generic skeleton."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameright.core.starter import build_starter
from gameright.core.starter import language_articles


class LanguageCarriageTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="starter-language-"))

    def test_gdscript_doc_carries_the_articles(self):
        # The carriage reads the Godot toolset as an optional
        # import; this suite runs in the tree's full install,
        # where the toolset stands.
        if language_articles.articles_body("gdscript") is None:
            self.skipTest("the godot toolset does not stand installed here")
        found = build_starter(
            self.root, modules=["language"], languages=["gdscript"])
        self.assertEqual(found.status, "PASS", found.lines)
        doc = (self.root / "documentation/protocol/language-gdscript.md").read_text(encoding="utf-8")
        self.assertIn("# Language: gdscript", doc)
        self.assertIn("## Indent", doc)
        self.assertIn("## Types", doc)
        self.assertIn("## Warnings", doc)
        self.assertIn("## Placement", doc)
        # The project's own configuration stands apart, under
        # its own head, in the scaffold's placeholder form.
        self.assertIn("## The project's own configuration", doc)
        self.assertIn("never graded", doc)

    def test_a_language_without_articles_keeps_the_skeleton(self):
        self.assertIsNone(language_articles.articles_body("python"))
        found = build_starter(
            self.root, modules=["language"], languages=["python"])
        self.assertEqual(found.status, "PASS", found.lines)
        doc = (self.root / "documentation/protocol/language-python.md").read_text(encoding="utf-8")
        self.assertIn("convention not yet chosen", doc)
        self.assertNotIn("## Indent", doc)


if __name__ == "__main__":
    unittest.main()
