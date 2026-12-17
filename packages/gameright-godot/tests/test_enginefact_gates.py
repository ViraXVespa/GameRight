"""Engine facts at the Godot gates (issue #949): the
no-project refusal names the tree's declared engine.

The pins: a tree declaring engine: other (or none) in
SETUP_NOTES.md is refused with the declaration named as
the reason; a tree declaring godot with no project.godot
standing is refused naming the disagreement; a tree with
no engine fact is refused in the standing words, exactly;
and a block naming no denominated engine refuses in the
record's own plain words.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-prove" / "src"))

from gameright.core import enginefact
from gameright.godot.gates import gd_load


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def notes_with_engine(value: str) -> str:
    return (
        "# Setup notes\n\nThe setup's record of itself.\n\n"
        "## Engine\n\n"
        + enginefact.render_block(value, "2026-12-17")
        + "\n"
    )


class NotAProjectTests(unittest.TestCase):
    def test_no_fact_standing_words(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = gd_load(root)
        text = "\n".join(found.lines)
        self.assertIn(f"No project.godot under {root.resolve()}.", text)
        self.assertIn("this tree has none to run", text)
        self.assertNotIn("declares engine", text)

    def test_declared_other_is_named(self):
        tmp, root = make_tree({"SETUP_NOTES.md": notes_with_engine("other")})
        self.addCleanup(tmp.cleanup)
        found = gd_load(root)
        text = "\n".join(found.lines)
        self.assertIn("declares engine: other in SETUP_NOTES.md", text)

    def test_declared_godot_without_project_names_disagreement(self):
        tmp, root = make_tree({"SETUP_NOTES.md": notes_with_engine("godot")})
        self.addCleanup(tmp.cleanup)
        found = gd_load(root)
        text = "\n".join(found.lines)
        self.assertIn("declares engine: godot in SETUP_NOTES.md", text)
        self.assertIn("the declaration and the tree disagree", text)

    def test_unreadable_block_refuses_in_its_own_words(self):
        tmp, root = make_tree({"SETUP_NOTES.md": notes_with_engine("unity")})
        self.addCleanup(tmp.cleanup)
        found = gd_load(root)
        text = "\n".join(found.lines)
        self.assertIn("not a denominated engine", text)


if __name__ == "__main__":
    unittest.main()
