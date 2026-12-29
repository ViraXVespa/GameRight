from judgekit import *  # noqa: F401,F403
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import judge


class DefaultCensusCacheTests(unittest.TestCase):
    """judge_for's default census, derived once per landscape
    (issue #2639): the census is a pure function of the installed
    tree a process stands against, so a second gated dispatch in
    the same landscape reads the first's derivation — and any
    move in the landscape (a replaced seam, a moved path, a
    metadata entry landing) derives fresh through the facade,
    exactly as an uncached read would."""

    def _counting_facade(self):
        real = judge.dist_records
        calls = []

        def counting():
            calls.append(1)
            return real()

        return counting, calls

    def test_one_derivation_per_landscape(self):
        counting, calls = self._counting_facade()
        with mock.patch.object(judge, "dist_records", counting):
            first = judge.judge_for("gameright.core.judge.records")
            second = judge.judge_for("gameright.core.judge.records")
        self.assertEqual(len(calls), 1)
        self.assertIsNotNone(first)
        self.assertEqual(first, second)

    def test_a_replaced_seam_derives_fresh(self):
        counting, calls = self._counting_facade()
        with mock.patch.object(judge, "dist_records", counting):
            judge.judge_for("gameright.core.judge.records")
        self.assertEqual(len(calls), 1)
        counting2, calls2 = self._counting_facade()
        with mock.patch.object(judge, "dist_records", counting2):
            judge.judge_for("gameright.core.judge.records")
        self.assertEqual(len(calls2), 1)
        self.assertEqual(len(calls), 1)

    def test_a_moved_landscape_derives_fresh(self):
        counting, calls = self._counting_facade()
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "zzz_fake-0.1.dist-info"
            with mock.patch.object(judge, "dist_records", counting):
                judge.judge_for("gameright.core.judge.records")
                self.assertEqual(len(calls), 1)
                marker.mkdir()
                sys.path.insert(0, tmp)
                try:
                    judge.judge_for("gameright.core.judge.records")
                finally:
                    sys.path.remove(tmp)
                self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
