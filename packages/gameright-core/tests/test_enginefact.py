"""Engine facts (issue #949): the tree's engine as a
declared fact of the tree.

The pins: the starter records a named engine in
SETUP_NOTES.md's gameright-engine block, in the scenario
block's form, and reports it as a field; an unknown engine
refuses in plain words naming the denominated ones, before
anything is written; a run that names no engine on a tree
that records none writes no block and assumes none; a
recorded engine stands across later runs that name none,
and naming another rewrites only the block; a block naming
no denominated engine refuses plainly at the starter and at
every tree_engine read; tree_engine takes the recorded fact
when one stands and the tree-content detection (a
project.godot at the root) when none does; and the Godot
surfaces' no-project refusals name a declared engine as
their reason, standing word-for-word as before when no
fact stands.
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import enginefact
from gameright.core.registry import GROUP_NAMES, load_registry
from gameright.core.starter import build_starter


def _full_surface() -> bool:
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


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


class BlockTests(unittest.TestCase):
    def test_round_trip(self):
        text = enginefact.render_block("godot", "2026-12-17")
        self.assertEqual(enginefact.parse_engine(text), "godot")

    def test_no_block_parses_none(self):
        self.assertIsNone(enginefact.parse_engine("# Setup notes\n"))
        self.assertIsNone(enginefact.parse_engine(""))

    def test_write_block_creates_replaces_appends(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        notes = root / "SETUP_NOTES.md"
        enginefact.write_block(notes, "other", "2026-12-17")
        self.assertEqual(enginefact.recorded_engine(root), ("other", None))
        enginefact.write_block(notes, "none", "2026-12-17")
        self.assertEqual(enginefact.recorded_engine(root), ("none", None))
        text = notes.read_text(encoding="utf-8")
        self.assertEqual(text.count(enginefact.MARK_START), 1)

    def test_recorded_unknown_value_is_a_problem(self):
        tmp, root = make_tree({"SETUP_NOTES.md": notes_with_engine("unity")})
        self.addCleanup(tmp.cleanup)
        value, problem = enginefact.recorded_engine(root)
        self.assertIsNone(value)
        self.assertIn("not a denominated engine", problem)
        self.assertIn("godot", problem)


class TreeEngineTests(unittest.TestCase):
    def test_detection_by_project_godot(self):
        tmp, root = make_tree({"project.godot": "; Engine configuration\n"})
        self.addCleanup(tmp.cleanup)
        self.assertEqual(
            enginefact.tree_engine(root), ("godot", False, None))

    def test_detection_without_project(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        self.assertEqual(
            enginefact.tree_engine(root), ("none", False, None))

    def test_recorded_fact_governs_over_content(self):
        tmp, root = make_tree({
            "project.godot": "; Engine configuration\n",
            "SETUP_NOTES.md": notes_with_engine("other"),
        })
        self.addCleanup(tmp.cleanup)
        self.assertEqual(
            enginefact.tree_engine(root), ("other", True, None))

    def test_unreadable_block_refuses_at_the_read(self):
        tmp, root = make_tree({"SETUP_NOTES.md": notes_with_engine("unity")})
        self.addCleanup(tmp.cleanup)
        engine, declared, problem = enginefact.tree_engine(root)
        self.assertIsNotNone(problem)
        self.assertFalse(declared)


class StarterTests(unittest.TestCase):
    @requires_full_surface
    def test_named_engine_is_recorded(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(root, engine="other")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["engine"], "other")
        self.assertEqual(enginefact.recorded_engine(root), ("other", None))
        notes = (root / "SETUP_NOTES.md").read_text(encoding="utf-8")
        self.assertIn("## Engine", notes)
        self.assertIn("- Engine: `other`", notes)

    @requires_full_surface
    def test_no_engine_records_no_block(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["engine"], "unrecorded")
        notes = (root / "SETUP_NOTES.md").read_text(encoding="utf-8")
        self.assertNotIn(enginefact.MARK_START, notes)

    def test_unknown_engine_refuses_before_writing(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(root, engine="unity")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not a denominated engine", "\n".join(found.lines))
        self.assertFalse((root / "SETUP_NOTES.md").exists())

    @requires_full_surface
    def test_recorded_engine_stands_and_changes(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        build_starter(root, engine="godot")
        found = build_starter(root)
        self.assertEqual(found.fields["engine"], "godot")
        found = build_starter(root, engine="none", force=True)
        self.assertEqual(found.fields["engine"], "none")
        self.assertEqual(enginefact.recorded_engine(root), ("none", None))
        self.assertIn(
            "engine: changed from godot to none",
            "\n".join(found.lines),
        )

    @requires_full_surface
    def test_engine_composes_with_scenario(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(root, scenario="solo", engine="godot")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["engine"], "godot")
        notes = (root / "SETUP_NOTES.md").read_text(encoding="utf-8")
        self.assertIn("gameright-scenario", notes)
        self.assertIn("gameright-engine", notes)
        # The solo profile's pre-filled skips survive the
        # composition — the engine section is a neighbour,
        # not a replacement.
        self.assertIn(
            "The coordination layer, by the solo profile's shape",
            notes,
        )

    def test_unreadable_block_refuses_the_starter(self):
        tmp, root = make_tree({"SETUP_NOTES.md": notes_with_engine("unity")})
        self.addCleanup(tmp.cleanup)
        found = build_starter(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "engine-unreadable")


class WriteFormTests(unittest.TestCase):
    """Issue #1093: the block writer carries the stated
    write form (docs/setup.md: the files the setup writes
    carry \\n endings on every platform; the write form
    names them). The byte read is the pin the issue names;
    the recorded kwargs follow the house's standing
    write-form pin — a byte read alone
    cannot see the platform text mode's translation on a
    platform whose text mode does not translate, so the
    form itself is pinned beside the bytes."""

    def _writes(self, notes):
        raise NotImplementedError

    def test_block_writes_carry_lf_bytes(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        notes = root / "SETUP_NOTES.md"
        seen: list[dict] = []
        real_write_text = Path.write_text

        def recording(self, data, *args, **kwargs):
            seen.append(kwargs)
            return real_write_text(self, data, *args, **kwargs)

        with mock.patch.object(Path, "write_text", recording):
            self._writes(notes)
        self.assertTrue(seen)
        for kwargs in seen:
            self.assertEqual(kwargs.get("newline"), "\n")
            self.assertEqual(kwargs.get("encoding"), "utf-8")
        data = notes.read_bytes()
        self.assertNotIn(b"\r\n", data)
        self.assertIn(b"\n", data)

    def _writes(self, notes):
        enginefact.write_block(notes, "other", "2026-12-17")
        notes.write_text(
            notes.read_text(encoding="utf-8") + "\nProse.\n",
            encoding="utf-8", newline="\n",
        )
        enginefact.write_block(notes, "none", "2026-12-18")


if __name__ == "__main__":
    unittest.main()
