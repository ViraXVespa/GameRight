"""Tests for the removal leg of affected selection
(issue #2123).

Pinned over a throwaway tree: a surface read by path from
a tools module, the module loaded by path from a test
kit, the kit imported by a test — the specimen's chain
(PR #2119's course, where the board found the reading
suites one cycle at a time because no derivation could
see them). A change removing the surface selects the
reading test with its chain shown; a removed path no
standing file reads derives nothing and keeps its
standing treatment; a file that writes the path authors
its own copy and is not a reader; and the classify
verdict answers the same derivation — a no-tests-confined
change that removes a read surface runs the tests, an
unread removal stands the job down as before.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameright.prove.affected import load_declaration, select_affected
from gameright.prove.ciclassify import classify


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


DECLARATION = """\
test_roots: [tests]
full_triggers: [pyproject.toml, design/affected.yaml]
no_tests: [docs/, *.md, generated/]
"""

READER = """\
from __future__ import annotations


def load(root):
    return (root / "generated" / "catalog.md").read_text(encoding="utf-8")
"""

KIT = """\
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_reader():
    spec = importlib.util.spec_from_file_location(
        "reader", ROOT / "tools" / "reader.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
"""

FIXTURE_KIT = """\
from __future__ import annotations


def stage(root):
    (root / "generated" / "catalog.md").write_text("fixture", encoding="utf-8")
"""

TEST_READER = """\
from __future__ import annotations

import unittest

from kit import load_reader


class ReaderTests(unittest.TestCase):
    def test_loads(self):
        self.assertTrue(load_reader())
"""

TEST_FIXTURE = """\
from __future__ import annotations

import unittest

from fixturekit import stage


class FixtureTests(unittest.TestCase):
    def test_stages(self):
        self.assertTrue(stage)
"""


def build_tree(root: Path) -> None:
    write(root, "design/affected.yaml", DECLARATION)
    write(root, "tools/reader.py", READER)
    write(root, "tests/kit.py", KIT)
    write(root, "tests/fixturekit.py", FIXTURE_KIT)
    write(root, "tests/test_reader.py", TEST_READER)
    write(root, "tests/test_fixture.py", TEST_FIXTURE)


class RemovalLegTests(unittest.TestCase):
    def test_removed_surface_selects_its_reading_test_with_the_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_tree(root)
            decl, problem = load_declaration(root)
            self.assertEqual(problem, "")
            sel = select_affected(root, decl, ["generated/catalog.md"])
            self.assertFalse(sel.full_suite)
            self.assertIn("tests/test_reader.py", sel.selected)
            self.assertIn(
                "generated/catalog.md removed", sel.selected["tests/test_reader.py"]
            )
            self.assertIn(
                "tools/reader.py", sel.selected["tests/test_reader.py"]
            )

    def test_the_writing_kits_test_is_not_a_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_tree(root)
            decl, _problem = load_declaration(root)
            sel = select_affected(root, decl, ["generated/catalog.md"])
            self.assertNotIn("tests/test_fixture.py", sel.selected)

    def test_unread_removal_derives_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_tree(root)
            decl, _problem = load_declaration(root)
            sel = select_affected(root, decl, ["generated/never-read.md"])
            self.assertFalse(sel.full_suite)
            self.assertEqual(sel.selected, {})

    def test_classify_runs_the_tests_for_a_read_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_tree(root)
            result = classify(
                root,
                event="pull_request",
                base_ref="main",
                changed=["generated/catalog.md"],
            )
            self.assertTrue(result.tests)
            self.assertIn("standing readers", result.tests_note)

    def test_classify_stands_down_for_an_unread_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_tree(root)
            result = classify(
                root,
                event="pull_request",
                base_ref="main",
                changed=["generated/never-read.md"],
            )
            self.assertFalse(result.tests)


if __name__ == "__main__":
    unittest.main()
