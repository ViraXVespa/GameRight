"""Bridge tests for the godot-qa package (packages/godot-qa).

The package is a standalone extraction (the imglib pattern): its own
suite lives under packages/godot-qa/tests and runs in CI. These tests
pin the repo-side contract from here: the package layout stays where
the prove surface and the deps declaration expect it, the checker
registry carries exactly the two shipped checkers, and the gameright prove
dupes/unused handlers degrade to a plain-words INFO result — never a
crash — when the package is not importable.

Unlike imglib, godot-qa is stdlib-only, so the behavioural tests need
no skip: the package is always importable from its source tree.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
PKG = REPO / "packages" / "godot-qa"
SRC = PKG / "src"

sys.path.insert(0, str(SRC))

from wdbtools import prove  # noqa: E402


class TestPackageLayout(unittest.TestCase):
    def test_layout(self) -> None:
        for rel in (
            "pyproject.toml",
            "README.md",
            "src/godot_qa/__init__.py",
            "src/godot_qa/__main__.py",
            "src/godot_qa/cli.py",
            "src/godot_qa/checkers.py",
            "src/godot_qa/model.py",
            "src/godot_qa/dupes.py",
            "src/godot_qa/unused.py",
            "tests/test_dupes.py",
            "tests/test_unused.py",
            "tests/test_standalone.py",
        ):
            self.assertTrue((PKG / rel).is_file(), rel)

    def test_pyproject_is_stdlib_only(self) -> None:
        text = (PKG / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('name = "godot-qa"', text)
        self.assertIn("dependencies = []", text)

    def test_deps_toml_declares_the_package(self) -> None:
        text = (REPO / "deps.toml").read_text(encoding="utf-8")
        self.assertIn("[godot-qa]", text)
        self.assertIn('module = "godot_qa"', text)


class TestRegistry(unittest.TestCase):
    def test_two_checkers(self) -> None:
        from godot_qa import checkers

        self.assertEqual(checkers.names(), ["dupes", "unused"])
        with self.assertRaises(KeyError):
            checkers.get("nope")


class TestProveSurface(unittest.TestCase):
    def _tree(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "scripts").mkdir(parents=True)
        body = "extends Node\n\nfunc shared():\n\tvar a = 1\n\tvar b = 2\n\tvar c = 3\n\tvar d = 4\n\treturn a + b + c + d\n"
        (root / "scripts" / "a.gd").write_text(body, encoding="utf-8")
        (root / "scripts" / "b.gd").write_text(body, encoding="utf-8")
        return root

    def test_dupes_check_runs(self) -> None:
        found = prove.dupes_check(self._tree())
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["exact"], 1)

    def test_unused_check_runs(self) -> None:
        found = prove.unused_check(self._tree())
        self.assertEqual(found.status, "PASS")
        self.assertIn("orphan_file", found.fields)

    def test_missing_package_degrades(self) -> None:
        # A None in sys.modules makes `import godot_qa` raise
        # ImportError: the builders must answer INFO, not raise.
        with mock.patch.dict(sys.modules, {"godot_qa": None}):
            found = prove.dupes_check(self._tree())
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields.get("godot_qa"), "missing")
        self.assertIn("pip install", found.lines[1])


if __name__ == "__main__":
    unittest.main()
