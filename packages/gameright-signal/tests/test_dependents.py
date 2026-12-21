"""The prerequisite dependents read is one issue's
neighborhood (issue #1259), not the reconciler's
whole-board read.
"""

from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import dependents as dependents_mod  # noqa: E402
from gameright.signal.dependents import scoped_dependents  # noqa: E402


class ScopedDependents(unittest.TestCase):
    def test_the_module_does_not_read_the_board(self):
        source = "\n".join(
            inspect.getsource(fn) for fn in (
                dependents_mod.read_neighborhood,
                dependents_mod.scoped_dependents,
                dependents_mod.gh_dependency_numbers,
                dependents_mod.live_scoped_dependents))
        self.assertNotIn("read_board", source)
        self.assertNotIn("github.issues", source)

    def test_direct_and_link_dependents_only(self):
        calls = []

        def blocked_by(repo, number):
            calls.append(("blocked_by", number))
            return {10: [5], 11: [5], 12: [10, 5]}.get(number, [])

        def blocking(repo, number):
            calls.append(("blocking", number))
            return {10: [20], 5: [10, 11, 12]}.get(number, [])

        found = scoped_dependents(
            "ViraXVespa/GameRight", 10,
            blocked_by=blocked_by, blocking=blocking)
        self.assertEqual(found, [20, 12])
        touched = {number for _kind, number in calls}
        self.assertTrue(touched <= {10, 5, 11, 12})
        self.assertNotIn(99, touched)

    def test_a_sibling_that_does_not_wait_is_not_delivered(self):
        def blocked_by(repo, number):
            return {10: [5], 11: [5]}.get(number, [])

        def blocking(repo, number):
            return {10: [20], 5: [10, 11]}.get(number, [])

        found = scoped_dependents(
            "ViraXVespa/GameRight", 10,
            blocked_by=blocked_by, blocking=blocking)
        self.assertEqual(found, [20])


if __name__ == "__main__":
    unittest.main()
