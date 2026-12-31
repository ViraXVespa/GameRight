from baselineslandingkit import *  # noqa: F401,F403
from baselineslandingkit import LandingModeTestsBase  # noqa: F401

class RenderFormTests(LandingModeTestsBase):
    """Issue #1943: the derivation as a render invokes it —
    under a stood-down gate, beyond-claim growth is reported
    as a measurement and nothing is written; the save act
    on the same tree refuses as it always has, and a defect
    fails the render too."""

    RULESET = "checks:\n  file-cap:\n    gate: off\n"

    def _gate_off_merge(self):
        write(self.root, "design/prove_rules.yaml", self.RULESET)
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: big.py banked at 150, gate off")
        self._git("checkout", "-b", "branch-c")
        sized(self.root, "src/big.py", 260)
        self._commit_all("branch C: big.py grows, unbanked")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-c", check=False
        )

    def test_render_measures_growth_under_a_stood_down_gate(self):
        self._gate_off_merge()
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD", render=True
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "measured")
        self.assertEqual(found.fields["measured"], "file-cap")
        self.assertEqual(found.fields["refused"], 0)
        self.assertTrue(
            any("measured, not blocking" in line for line in found.lines),
            found.lines,
        )
        # Nothing was written: the banked record stands at 150.
        self.assertEqual(self._records(CAP)["src/big.py"]["bytes"], 150)

    def test_the_save_act_on_the_same_tree_still_refuses(self):
        self._gate_off_merge()
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")

    def test_render_measures_growth_under_an_enabled_false_stand_down(self):
        # GR #2967: the trees' declared stand-down stands in
        # the enabled form (GR #2868's facts, DD #3167) — the
        # selection is one, and the render honours the same
        # declaration the umbrella reads.
        write(
            self.root, "design/prove_rules.yaml",
            "checks:\n  file-cap:\n    enabled: false\n",
        )
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: big.py banked at 150, enabled false")
        self._git("checkout", "-b", "branch-c")
        sized(self.root, "src/big.py", 260)
        self._commit_all("branch C: big.py grows, unbanked")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-c", check=False
        )
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD", render=True
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "measured")
        self.assertEqual(found.fields["refused"], 0)
        self.assertEqual(self._records(CAP)["src/big.py"]["bytes"], 150)

    def test_render_with_the_gate_on_still_refuses(self):
        write(self.root, "design/prove_rules.yaml", "checks:\n  file-cap:\n    gate: on\n")
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: big.py banked at 150, gate on")
        self._git("checkout", "-b", "branch-c")
        sized(self.root, "src/big.py", 260)
        self._commit_all("branch C: big.py grows, unbanked")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-c", check=False
        )
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD", render=True
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
    def test_conflicted_baseline_derives_over_the_merged_tree(self):
        self._two_branch_tree()
        standing = (self.root / CAP).read_text(encoding="utf-8")
        self.assertIn("<<<<<<<", standing)
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "banked")
        self.assertEqual(found.fields["landing_with"], "MERGE_HEAD")
        self.assertTrue(
            any("re-derived at landing" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any("idempotent" in line for line in found.lines), found.lines
        )
        records = self._records(CAP)
        self.assertEqual(records["src/big.py"]["bytes"], 200)
        self.assertEqual(
            records["src/big.py"]["raises"],
            [{"from": 150, "to": 200, "reason": "alpha growth",
              "issue": "#111"}],
        )
        self.assertEqual(records["src/other.py"]["bytes"], 180)
        self.assertEqual(
            records["src/other.py"]["raises"],
            [{"from": None, "to": 180, "reason": "beta entry",
              "issue": "#222"}],
        )
        self._commit_all("land B: baseline derived at landing")
        landed = (self.root / CAP).read_bytes()
        again = baselines_report(
            self.root, save=True, landing_with="HEAD"
        )
        self.assertEqual(again.status, "PASS", again.lines)
        self.assertEqual((self.root / CAP).read_bytes(), landed)
