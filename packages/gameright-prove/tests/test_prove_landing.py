from provekit import *  # noqa: F401,F403
from provebasekit import LandingBaselineTestsBase  # noqa: E402,F401

class LandingBaselineTests(LandingBaselineTestsBase):
    def test_two_docs_landings_in_either_order_derive_one_baseline(self):
        outcomes = []
        for first, second in (
            ("branch-a", "branch-b"),
            ("branch-b", "branch-a"),
        ):
            self._two_branch_docs_tree()
            self._land_docs_branch(first, second)
            records = self._records(self.DOCS_BASELINE)
            self.assertEqual(records, self._expected_docs_records())
            # The landed baseline is the recomputation over the
            # merged tree: a plain save of the same tree writes
            # the same measured sizes.
            found = docs_size(
                self.root,
                tiers=self.TIERS,
                save_baseline="design/recomputed.json",
            )
            self.assertEqual(found.status, "PASS", found.lines)
            recomputed = self._records("design/recomputed.json")
            self.assertEqual(
                {p: r["bytes"] for p, r in recomputed.items()},
                {p: r["bytes"] for p, r in records.items()},
            )
            # And the landed tree judges clean against it.
            found = docs_size(self.root, tiers=self.TIERS)
            self.assertEqual(found.status, "PASS", found.lines)
            outcomes.append(records)
            if first == "branch-a":
                # Rebuild the fixture from scratch for the
                # opposite landing order.
                self._tmp = tempfile.TemporaryDirectory()
                self.addCleanup(self._tmp.cleanup)
                self.root = Path(self._tmp.name) / "tree"
                self.root.mkdir()
                self._git("init", "-b", "main")
                self._git("config", "user.name", "Landing Test")
                self._git(
                    "config", "user.email", "landing@example.invalid"
                )
        self.assertEqual(outcomes[0], outcomes[1])

    def test_landing_refuses_growth_beyond_every_claim(self):
        write(self.root, "docs/shared.md", "x" * 12_500)
        write(
            self.root,
            self.DOCS_BASELINE,
            json.dumps(
                [{"path": "docs/shared.md", "bytes": 12_500}], indent=2
            )
            + "\n",
        )
        self._commit_all("base")
        self._git("checkout", "-b", "branch-a")
        write(self.root, "docs/shared.md", "x" * 13_000)
        found = self._docs_save(allow_raise=("branch A growth", "#111"))
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch A: shared grows")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        write(self.root, "docs/shared.md", "x" * 12_800)
        found = self._docs_save(allow_raise=("branch B growth", "#222"))
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch B: shared grows")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land branch-b", "branch-b")
        self._git("checkout", "branch-a")
        self._git("merge", "--no-commit", "--no-ff", "main", check=False)
        # The merge's combined content stands at more than either
        # landing measured — growth no claim covers.
        write(self.root, "docs/shared.md", "x" * 13_500)
        before = (self.root / self.DOCS_BASELINE).read_bytes()
        found = self._docs_save(landing_with="MERGE_HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "baseline-raise-refused")
        self.assertTrue(
            any(
                "docs/shared.md" in line and "13000 -> 13500" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertTrue(
            any("--allow-raise" in line for line in found.lines),
            found.lines,
        )
        # Issue #701: the landing derivation's beyond-claim
        # refusal names the remedy in its own text — trim
        # or split the page to within its recorded claim,
        # the raise the named exception.
        self.assertTrue(
            any(
                "trim or split" in line and "the exception" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(
            (self.root / self.DOCS_BASELINE).read_bytes(), before
        )
        # Under an allowance the move lands, recorded on the
        # entry beside both landings' records as the landing
        # derivation composes them (issue #2100): the landed
        # main's record whole, then the landing branch's
        # record re-saved against the merged state — from
        # main's end, carrying its own reason and issue —
        # never the two sides' records standing parallel
        # from the same point.
        found = self._docs_save(
            landing_with="MERGE_HEAD",
            allow_raise=("the merge combined both growths", "#661"),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        record = self._records(self.DOCS_BASELINE)["docs/shared.md"]
        self.assertEqual(record["bytes"], 13_500)
        self.assertEqual(
            record["raises"],
            [
                {
                    "from": 12_500,
                    "to": 12_800,
                    "reason": "branch B growth",
                    "issue": "#222",
                },
                {
                    "from": 12_800,
                    "to": 13_000,
                    "reason": "branch A growth",
                    "issue": "#111",
                },
                {
                    "from": 13_000,
                    "to": 13_500,
                    "reason": "the merge combined both growths",
                    "issue": "#661",
                },
            ],
        )
