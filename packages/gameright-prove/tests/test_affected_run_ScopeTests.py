from __future__ import annotations
from affectedrunkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.prove.affected import load_declaration
from gameright.prove.affectedrun import affected
from affectedrunkit import PASSING, write


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "tests/test_ok.py", PASSING)
        # A nested tree: a staged copy of another project,
        # carrying its own design/ directory; its test fails
        # by design, as a benchmark subject's may.
        write(self.root, "subjects/demo/tree/design/notes.md", "the subject's own\n")
        write(self.root, "subjects/demo/tree/tests/test_designed.py",
              "import unittest\n\n"
              "class T(unittest.TestCase):\n"
              "    def test_designed_failure(self):\n"
              "        self.assertEqual(1, 2)\n")

    def test_discovery_passes_over_the_nested_tree(self):
        decl, problem = load_declaration(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(decl.test_roots, ["tests"])
        self.assertEqual(decl.nested_trees, ["subjects/demo/tree"])

    def test_the_nested_suite_is_never_selected_or_run(self):
        found = affected(self.root, files_arg="anything.py", all_tests=True, run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["run_exit"], 0)
        self.assertEqual(found.fields["selected"], 1)
        scope = [line for line in found.lines if "scope:" in line]
        self.assertTrue(any("subjects/demo/tree" in line for line in scope), found.lines)

    def test_a_declaration_naming_the_nested_tests_governs(self):
        write(self.root, "design/affected.yaml",
              "test_roots: [subjects/demo/tree/tests]\n")
        decl, problem = load_declaration(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(decl.test_roots, ["subjects/demo/tree/tests"])
        self.assertEqual(decl.nested_trees, [])


if __name__ == "__main__":
    unittest.main()
