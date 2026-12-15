from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from godot_qa import checkers
from godot_qa.model import Report

import fixtures


class Registry(unittest.TestCase):
    def test_checkers_registered(self):
        self.assertEqual(checkers.names(), ["depgraph", "dupes", "unused"])

    def test_get_unknown_raises(self):
        with self.assertRaises(KeyError):
            checkers.get("nope")

    def test_checker_run_dispatches(self):
        with tempfile.TemporaryDirectory() as td:
            root = fixtures.dupes_tree(Path(td))
            rep = checkers.get("dupes").run(root)
        self.assertIsInstance(rep, Report)
        self.assertEqual(rep.checker, "dupes")

    def test_result_line_grammar(self):
        rep = Report(checker="x", status="PASS", counts={}, rows=[], lines=[], fields={"a": 1})
        self.assertEqual(rep.result_line(), "RESULT PASS a=1")


if __name__ == "__main__":
    unittest.main()
