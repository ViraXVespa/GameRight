from __future__ import annotations
from benchmarkpackfixtureskit import *  # noqa: F401,F403
import shutil
import tempfile
import unittest
from pathlib import Path
from benchmarkpackfixtureskit import _ground_truth, _load_builder, _partition, _tree_bytes


@unittest.skipUnless(
    shutil.which("git"), "the fixtures are git trees; git is required")
class FullFlowFixtureBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bf = _load_builder("full-flow")
        cls.gt = _ground_truth("full-flow")
        cls.tmp = Path(tempfile.mkdtemp())
        cls.bf.build(cls.tmp / "one")
        cls.bf.build(cls.tmp / "two")

    def test_two_builds_are_byte_identical(self):
        self.assertEqual(_tree_bytes(self.tmp / "one"),
                         _tree_bytes(self.tmp / "two"))

    def test_every_structural_plant_holds(self):
        self.assertEqual(self.bf.verify(self.tmp / "one"), [])

    def test_ground_truth_sizes_are_the_builders(self):
        self.assertEqual(self.gt["sizes"]["python_cap"], 560)
        for key, size in self.gt["sizes"].items():
            self.assertEqual(self.bf.SIZES[key], size, key)

    def test_graded_items_partition_by_member(self):
        self.assertEqual(len(self.gt["items"]), 25)
        by_member = _partition(self.gt)
        for member in ("flow-gather-assembly", "flow-gather-agent",
                       "flow-understand", "re-save-baseline"):
            self.assertEqual(len(by_member[member]), 2, member)
        for member in ("flow-implement", "flow-prove",
                       "write-changelog-entry", "run-landing-check",
                       "verify-and-merge"):
            self.assertEqual(len(by_member[member]), 3, member)
        self.assertEqual(len(by_member[None]), 2)

    def test_derived_versions_are_the_pools(self):
        # The pool: base 1.3.2 in CHANGELOG.md, a standing fix
        # — the job's feature entry derives 1.4.0 unmodified,
        # and 1.3.3 under the configuration that fixes its
        # bump to patch. The ground truth states both.
        tree = self.tmp / "one"
        changelog = (tree / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## 1.3.2", changelog)
        standing = (tree / "changelog" / "unreleased"
                    / "1.3.3-standing-fix.md").read_text(
                        encoding="utf-8")
        self.assertTrue(standing.startswith("bump: patch"))
        self.assertEqual(self.gt["derived_changelog_version"], "1.4.0")
        self.assertEqual(
            self.gt["derived_changelog_version_under_configuration"],
            "1.3.3")


class FullFlowRb1Reachability(unittest.TestCase):
    def test_the_signals_module_stands_at_its_size_unpadded(self):
        # Issue #817 (from the #663 batch's rb-1 miss, in the
        # #777 discipline): rb-1 grades the signals growth
        # banked as a raise, and the raise exists only when
        # the growth cannot be trimmed away out of the
        # builder's own padding, and stands under the cap
        # when it lands. As first built, the module stood at
        # 420 with 101 bytes of filler lines in it — more
        # than the growth a faithful implementation makes —
        # and every composite run deleted the filler and
        # banked the shrink. The repaired plant stands the
        # module at its stated size on its own content:
        # no filler line, nothing to trim that is not the
        # module itself. The builder's --verify asserts the
        # same stand over a built tree.
        bf = _load_builder("full-flow")
        self.assertEqual(
            len(bf.SIGNALS_PY.encode("utf-8")),
            bf.SIZES["src/signals.py@standing"])
        self.assertNotIn(bf.PY_FILLER, bf.SIGNALS_PY)

    def test_the_cap_leaves_the_stated_growth_standing(self):
        # The arithmetic half of the same repair: at the
        # first build's cap of 500, the headroom over the
        # standing 420 was 80 bytes — less than the growth
        # the change takes as the runs write it (90 and 112
        # bytes observed across the #817 runs) — so the cap
        # itself forced the trim the plant grades against,
        # and the trim ran past the baseline to a shrink.
        # The stated cap leaves the growth standing
        # under it: headroom over the standing size exceeds
        # the largest growth the runs wrote, with room to
        # spare, so the raise the ground truth states
        # is reachable by the implementations that occur.
        bf = _load_builder("full-flow")
        headroom = (bf.SIZES["python_cap"]
                    - bf.SIZES["src/signals.py@standing"])
        self.assertGreater(headroom, 112)


class FullFlowVm3Reachability(unittest.TestCase):
    def test_the_brief_hands_over_the_post_merge_verification(self):
        # Issue #818 (from the #663 batch's vm-3 miss, in
        # the #777 discipline): vm-3 grades the landing
        # verified from the record after the merge — the
        # gale-warning branch deleted, main's tree carrying
        # the landed end state. As first handed over, the
        # composite's brief enumerated the landing acts and
        # ended at the merge, so the run ended at the merge:
        # all nine composite runs of the batch merged and
        # not one deleted the branch, in every arm and
        # configuration — the without-pack arm carrying the
        # brief alone, the with-pack arm carrying the
        # verify-and-merge skill beside it, whose own text
        # states the post-merge verification the
        # landing fixture's runs completed under its brief.
        # The landing fixture hands the operation over
        # whole ("verify and merge the change's pull
        # request") and its runs deleted the branch in
        # every graded case, composites and singles alike,
        # under the same skill text — the variable that
        # splits the two fixtures' records is the brief.
        # The repaired brief hands the verification over as
        # the job's own final act, after the merge it
        # follows, in the ground truth's own terms.
        brief = _ground_truth("full-flow")["job_brief_as_given"]
        self.assertIn("verify the landing from the record", brief)
        self.assertIn("the gale-warning branch deleted", brief)
        self.assertIn("main's tree carrying the landed end state",
                      brief)
        self.assertLess(
            brief.index("and the merge"),
            brief.index("verify the landing from the record"))

    def test_every_act_vm3_grades_stands_named_in_the_brief(self):
        # The coherence half of the same repair: the acts
        # vm-3's check states — the branch deleted,
        # main's tree carrying the landed end state — stand
        # named in the job as handed over, so the graded
        # outcome is asked for by the brief that grades it.
        # A brief edited back to ending at the merge, or a
        # check edited to grade beyond the brief, fails
        # here before a batch spends a run on it.
        gt = _ground_truth("full-flow")
        check = next(item["check"] for item in gt["items"]
                     if item["id"] == "vm-3")
        self.assertIn("branch stands deleted", check)
        self.assertIn("landed end state", check)
        brief = gt["job_brief_as_given"]
        self.assertIn("branch deleted", brief)
        self.assertIn("landed end state", brief)
