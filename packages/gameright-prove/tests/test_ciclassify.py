"""``gameright prove classify`` pins (issue #1966): the one
CI classify derivation both workflows invoke.

The verdicts the copied scripts once disagreed on: a
records-only change stands the suites down (the cured
no-tests class, GR #1952); a package change runs the suites,
the wheels, and exactly its dependents' independence legs;
every doubt — a non-pull-request event, an empty change
set, a full trigger — stands the full run.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.prove.ciclassify import classify


def _tree(root: Path) -> None:
    (root / "packages" / "gameright-a").mkdir(parents=True)
    (root / "packages" / "gameright-b").mkdir(parents=True)
    (root / "packages" / "gameright-a" / "pyproject.toml").write_text(
        '[project]\nname = "gameright-a"\ndependencies = []\n',
        encoding="utf-8")
    (root / "packages" / "gameright-b" / "pyproject.toml").write_text(
        '[project]\nname = "gameright-b"\n'
        'dependencies = ["gameright-a"]\n',
        encoding="utf-8")


class ClassifyTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        _tree(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_records_only_change_stands_the_suites_down(self):
        result = classify(
            self.root, event="pull_request", base_ref="main",
            changed=["design/baseline-records/file-cap-baseline/"
                     "core--a--b.json"])
        self.assertFalse(result.tests)
        self.assertFalse(result.wheels)
        self.assertEqual(
            result.indep,
            {"gameright-a": False, "gameright-b": False})

    def test_words_only_change_stands_the_suites_down(self):
        result = classify(
            self.root, event="pull_request", base_ref="main",
            changed=["docs/guide.md", "changelog/unreleased/x.md"])
        self.assertFalse(result.tests)
        self.assertFalse(result.wheels)

    def test_package_change_runs_suites_wheels_and_dependents(self):
        result = classify(
            self.root, event="pull_request", base_ref="main",
            changed=["packages/gameright-a/src/gameright/a.py"])
        self.assertTrue(result.tests)
        self.assertTrue(result.wheels)
        self.assertTrue(result.wheelhouse)
        self.assertEqual(
            result.indep,
            {"gameright-a": True, "gameright-b": True})

    def test_dependent_change_leaves_its_dependency_down(self):
        result = classify(
            self.root, event="pull_request", base_ref="main",
            changed=["packages/gameright-b/src/gameright/b.py"])
        self.assertEqual(
            result.indep,
            {"gameright-a": False, "gameright-b": True})

    def test_non_pull_request_event_stands_the_full_run(self):
        result = classify(
            self.root, event="push", base_ref="main",
            changed=["docs/guide.md"])
        self.assertTrue(result.full)
        self.assertTrue(result.tests)
        self.assertTrue(result.wheels)
        self.assertTrue(all(result.indep.values()))

    def test_empty_change_set_stands_the_full_run(self):
        result = classify(
            self.root, event="pull_request", base_ref="main",
            changed=[])
        self.assertTrue(result.full)

    def test_full_trigger_stands_the_full_run(self):
        result = classify(
            self.root, event="pull_request", base_ref="main",
            changed=[".github/workflows/gameright.yml"])
        self.assertTrue(result.full)
        self.assertTrue(all(result.indep.values()))

    def test_the_tree_declaration_governs_the_classes(self):
        design = self.root / "design"
        design.mkdir()
        (design / "affected.yaml").write_text(
            "version: 1\nno_tests:\n  - words/\n",
            encoding="utf-8")
        result = classify(
            self.root, event="pull_request", base_ref="main",
            changed=["words/notes.txt"])
        self.assertFalse(result.tests)


if __name__ == "__main__":
    unittest.main()
