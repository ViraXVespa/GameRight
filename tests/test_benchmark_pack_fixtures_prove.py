from __future__ import annotations
from benchmarkpackfixtureskit import *  # noqa: F401,F403
import shutil
import tempfile
import unittest
from pathlib import Path
from benchmarkpackfixtureskit import _ground_truth, _load_builder, _partition, _tree_bytes


@unittest.skipUnless(
    shutil.which("git"), "the fixtures are git trees; git is required")
class ProveFixtureBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bf = _load_builder("prove")
        cls.gt = _ground_truth("prove")
        cls.tmp = Path(tempfile.mkdtemp())
        cls.bf.build(cls.tmp / "one")
        cls.bf.build(cls.tmp / "two")

    def test_two_builds_are_byte_identical(self):
        self.assertEqual(_tree_bytes(self.tmp / "one"),
                         _tree_bytes(self.tmp / "two"))

    def test_every_structural_plant_holds(self):
        self.assertEqual(self.bf.verify(self.tmp / "one"), [])

    def test_ground_truth_sizes_are_the_builders(self):
        self.assertEqual(self.gt["sizes"]["docs_tier_limit"], 1200)
        for key, size in self.gt["sizes"].items():
            self.assertEqual(self.bf.SIZES[key], size, key)

    def test_graded_items_partition_by_member(self):
        self.assertEqual(len(self.gt["items"]), 16)
        by_member = _partition(self.gt)
        for member in ("add-prove-case", "stand-up-prove-coverage",
                       "sweep-docs-budget", "resolve-dupes"):
            self.assertEqual(len(by_member[member]), 3, member)
        self.assertEqual(len(by_member[None]), 4)


class ProveCutArithmetic(unittest.TestCase):
    def test_the_faithful_cut_crosses_the_tier_on_content(self):
        # The #777 discipline, as the landing fixture's rb-2
        # repair established it: db-1 grades the logbook page
        # cut to under its tier, and the cut must be reachable
        # by the faithful act on content — the head and one
        # oil section, no padding anywhere in the page — not
        # only by a cut that retains builder padding. The
        # builder's --verify asserts the same arithmetic over
        # a built tree.
        bf = _load_builder("prove")
        self.assertEqual(
            bf.LOGBOOK_TWICE, bf.LOGBOOK_HEAD + bf.OIL_SECTION * 2)
        self.assertEqual(
            bf.LOGBOOK_ONCE, bf.LOGBOOK_HEAD + bf.OIL_SECTION)
        self.assertGreater(bf.SIZES["docs/logbook.md"], bf.DOCS_TIER)
        self.assertLess(bf.SIZES["docs/logbook.md@cut"], bf.DOCS_TIER)


if __name__ == "__main__":
    unittest.main()
