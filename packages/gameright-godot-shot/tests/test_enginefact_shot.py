"""Engine facts at the shot preflight (issue #949): the
no-project refusal names the tree's declared engine.

The pins: a tree declaring engine: other (or none) in
SETUP_NOTES.md is refused with the declaration named as
the reason; a tree declaring godot with no project.godot
standing is refused naming the disagreement; a tree with
no engine fact is refused in the standing words, exactly;
and a block naming no stated engine refuses in the
record's own plain words.
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import enginefact
from gameright.godot_shot import driver
from gameright.godot_shot.driver import _preflight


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


class PreflightEngineTests(unittest.TestCase):
    def refuse(self, root: Path) -> str:
        binary, blocked = _preflight(root, "")
        self.assertEqual(binary, "")
        self.assertIsNotNone(blocked)
        return "\n".join(blocked.lines)

    def test_no_fact_standing_words(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        text = self.refuse(root)
        self.assertIn(f"No project.godot under {root}.", text)
        self.assertIn("Shot runs launch a Godot project", text)
        self.assertNotIn("declares engine", text)

    def test_declared_other_is_named(self):
        tmp, root = make_tree({"SETUP_NOTES.md": notes_with_engine("other")})
        self.addCleanup(tmp.cleanup)
        text = self.refuse(root)
        self.assertIn("declares engine: other in SETUP_NOTES.md", text)

    def test_declared_godot_without_project_names_disagreement(self):
        tmp, root = make_tree({"SETUP_NOTES.md": notes_with_engine("godot")})
        self.addCleanup(tmp.cleanup)
        text = self.refuse(root)
        self.assertIn("declares engine: godot in SETUP_NOTES.md", text)
        self.assertIn("the declaration and the tree disagree", text)

    def test_unreadable_block_refuses_in_its_own_words(self):
        tmp, root = make_tree({"SETUP_NOTES.md": notes_with_engine("unity")})
        self.addCleanup(tmp.cleanup)
        text = self.refuse(root)
        self.assertIn("not a stated engine", text)


class PreflightBinaryTests(unittest.TestCase):
    """The resolved binary's judgement (issue #946): a path
    is judged as a file, a bare name against PATH — and a
    path carrying the Windows separator is a path. The
    separator test once read only "/", so a resolved
    C:\\... binary fell through to the name judgement and
    every standing binary on a Windows host was refused
    as not found."""

    def test_a_backslash_path_is_judged_as_a_path(self):
        tmp, root = make_tree({"project.godot": ""})
        self.addCleanup(tmp.cleanup)
        real_is_file = Path.is_file

        def is_file(path):
            if str(path) == "C:\\tools\\godot.exe":
                return True
            return real_is_file(path)

        with mock.patch(
            "gameright.godot_shot.driver.preflight.godot_binary", lambda arg: "C:\\tools\\godot.exe"
        ), mock.patch.object(Path, "is_file", is_file), mock.patch.object(
            driver.shutil, "which", lambda name: None
        ):
            binary, blocked = _preflight(root, "")
        self.assertEqual(binary, "C:\\tools\\godot.exe")
        self.assertIsNone(blocked)


if __name__ == "__main__":
    unittest.main()
