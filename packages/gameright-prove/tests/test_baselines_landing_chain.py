from baselineslandingkit import *  # noqa: F401,F403
from baselineslandingkit import LandingModeTestsBase  # noqa: E402,F401


class LandingChainCompositionTests(LandingModeTestsBase):
    """Issue #2100: both sides of a merge-up raised the
    same entry. The derivation composes the chain as
    current main's chain plus the landing change's
    re-saved raises — never the two sides' chains
    concatenated in side order, which walk back on
    themselves and leave the base's standing bytes
    uncovered under the coverage read."""

    def _both_sides_raised(self, ours_size, ours_pair, theirs_size, theirs_pair):
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: big.py banked at 150")
        self._git("checkout", "-b", "branch-a")
        sized(self.root, "src/big.py", ours_size)
        saved = file_cap(
            self.root, save_baseline=CAP, allow_raise=ours_pair
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch A: big.py grows")
        self._git("checkout", "main")
        sized(self.root, "src/big.py", theirs_size)
        saved = file_cap(
            self.root, save_baseline=CAP, allow_raise=theirs_pair
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("main: big.py grows")
        self._git("checkout", "branch-a")
        self._git(
            "merge", "--no-commit", "--no-ff", "main", check=False
        )

    def test_the_change_raise_is_resaved_over_mains_chain(self):
        # The DD #2923 shape: the landing side raised the
        # entry past the incoming side. The derived chain
        # is main's raise whole, then the change's raise
        # re-saved against the merged state — from main's
        # end to the merged value, carrying the change's
        # own reason and issue.
        self._both_sides_raised(
            300, ("alpha growth", "#111"), 200, ("main growth", "#333")
        )
        sized(self.root, "src/big.py", 300)
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(found.status, "PASS", found.lines)
        entry = self._records(CAP)["src/big.py"]
        self.assertEqual(entry["bytes"], 300)
        self.assertEqual(
            entry["raises"],
            [
                {"from": 150, "to": 200,
                 "reason": "main growth", "issue": "#333"},
                {"from": 200, "to": 300,
                 "reason": "alpha growth", "issue": "#111"},
            ],
        )

    def test_main_outraising_the_change_leaves_mains_chain_whole(self):
        # The incoming chain already reaches the merged
        # value: the change's raise states no move past
        # it, and the derived chain is main's, whole.
        self._both_sides_raised(
            200, ("alpha growth", "#111"), 300, ("main growth", "#333")
        )
        sized(self.root, "src/big.py", 300)
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(found.status, "PASS", found.lines)
        entry = self._records(CAP)["src/big.py"]
        self.assertEqual(entry["bytes"], 300)
        self.assertEqual(
            entry["raises"],
            [
                {"from": 150, "to": 300,
                 "reason": "main growth", "issue": "#333"},
            ],
        )

    def test_a_side_chain_that_does_not_walk_is_refused(self):
        # A side whose own records do not walk from the
        # base's end cannot be composed: the derivation
        # refuses in plain words and banks nothing,
        # rather than producing the interleaved form.
        self._both_sides_raised(
            300, ("alpha growth", "#111"), 200, ("main growth", "#333")
        )
        sized(self.root, "src/big.py", 300)
        self._git("merge", "--abort")
        data = json.loads((self.root / CAP).read_text(encoding="utf-8"))
        for record in data:
            if record.get("path") == "src/big.py":
                record["raises"][0]["from"] = 999
        write(
            self.root, CAP, json.dumps(data, indent=2) + "\n"
        )
        self._commit_all("branch A: the chain is broken by hand")
        self._git(
            "merge", "--no-commit", "--no-ff", "main", check=False
        )
        sized(self.root, "src/big.py", 300)
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "cannot state the raise chain" in line
                for line in found.lines
            ),
            found.lines,
        )
