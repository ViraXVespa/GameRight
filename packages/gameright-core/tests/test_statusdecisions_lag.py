from statusdecisionskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.statusdecisions import (
    parse_register,
    parse_stamp,
    run_cards,
    run_decisions_check,
    run_lag_check,
)
from statusdecisionskit import NOW, write_tree


class LagTests(unittest.TestCase):
    def lag(self, files, names):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        write_tree(root, files)
        found, section = run_lag_check(
            [root / name for name in names], now=NOW
        )
        tmp.cleanup()
        return found, section

    def test_a_fresh_stamp_passes(self):
        found, section = self.lag(
            {
                "surface.md": (
                    "# Surface\n\n<!-- lag-stamp: reconciled "
                    "2026-12-13T20:00:00Z against the board; "
                    "bound 1d -->\n"
                )
            },
            ["surface.md"],
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["rows"][0]["state"], "fresh")

    def test_a_stamp_past_its_declared_bound_is_stale(self):
        found, section = self.lag(
            {
                "surface.md": (
                    "# Surface\n\n<!-- lag-stamp: reconciled "
                    "2026-12-10T00:00:00Z against the board; "
                    "bound 1d -->\n"
                )
            },
            ["surface.md"],
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["rows"][0]["state"], "stale")

    def test_an_unstamped_surface_is_a_defect(self):
        found, section = self.lag(
            {"surface.md": "# Surface\n\nNo stamp here.\n"},
            ["surface.md"],
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["rows"][0]["state"], "unstamped")

    def test_a_malformed_stamp_is_a_defect(self):
        stamp, problem = parse_stamp(
            "<!-- lag-stamp: reconciled recently against "
            "the board; bound a while -->\n"
        )
        self.assertIsNone(stamp)
        self.assertIsNotNone(problem)
        stamp, problem = parse_stamp(
            "<!-- lag-stamp: reconciled 2026-12-13T20:00:00Z "
            "against the board; bound 1d -->\n"
            "<!-- lag-stamp: reconciled 2026-12-13T21:00:00Z "
            "against the board; bound 1d -->\n"
        )
        self.assertIsNone(stamp)
        self.assertIn("2 stamp lines", problem)

    def test_a_future_stamp_is_malformed(self):
        found, section = self.lag(
            {
                "surface.md": (
                    "<!-- lag-stamp: reconciled "
                    "2026-12-14T00:00:00Z against the board; "
                    "bound 1d -->\n"
                )
            },
            ["surface.md"],
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["rows"][0]["state"], "malformed-stamp")

    def test_a_missing_surface_is_unverified(self):
        found, section = self.lag({}, ["absent.md"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
