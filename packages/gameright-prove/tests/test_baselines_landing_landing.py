from baselineslandingkit import *  # noqa: F401,F403
from baselineslandingkit import LandingModeTestsBase  # noqa: E402,F401

class LandingModeTests(LandingModeTestsBase):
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

    def test_beyond_claim_growth_refuses_then_banks_under_the_pair(self):
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: big.py banked at 150")
        self._git("checkout", "-b", "branch-c")
        sized(self.root, "src/big.py", 260)
        self._commit_all("branch C: big.py grows, unbanked")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-c", check=False
        )
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertEqual(self._records(CAP)["src/big.py"]["bytes"], 150)
        banked = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD",
            allowance=("the merge combined growth", "#735"),
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        entry = self._records(CAP)["src/big.py"]
        self.assertEqual(entry["bytes"], 260)
        self.assertEqual(
            entry["raises"],
            [{"from": 150, "to": 260,
              "reason": "the merge combined growth", "issue": "#735"}],
        )

    def test_two_sided_component_growth_derives_unattended(self):
        # Issue #1286's specimen, reduced: two branches grow
        # different files of one component from a shared
        # ancestor, each growth banked under its pair; the
        # merged tree's component total is the ancestor plus
        # both growths, beyond either side's recorded total.
        # Every byte of the rise stands in the claims'
        # per-file records, so the derivation composes it
        # with no pair of its own: the component record
        # carries the union of the two sides' recorded
        # raises and no synthesized one, and the composed
        # baseline stands as a fixed point.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "file_components:\n"
            "  core:\n"
            "    paths: [src/*]\n",
        )
        sized(self.root, "src/a.py", 150)
        sized(self.root, "src/b.py", 100)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: core banked at 250")
        self._git("checkout", "-b", "branch-a")
        sized(self.root, "src/a.py", 200)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("alpha growth", "#111"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch A: a.py grows, core at 300")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        sized(self.root, "src/b.py", 160)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("beta growth", "#222"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch B: b.py grows, core at 310")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land A", "branch-a")
        self._git("checkout", "branch-b")
        self._git(
            "merge", "--no-commit", "--no-ff", "main", check=False
        )
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "banked")
        data = json.loads((self.root / CAP).read_text(encoding="utf-8"))
        core = next(r for r in data if r.get("component") == "core")
        self.assertEqual(core["bytes"], 360)
        raises = sorted(
            (r["from"], r["to"], r["issue"]) for r in core["raises"]
        )
        self.assertEqual(
            raises,
            [(250, 300, "#111"), (250, 310, "#222")],
        )
        self._commit_all("land B: baseline derived at landing")
        landed = (self.root / CAP).read_bytes()
        again = baselines_report(
            self.root, save=True, landing_with="HEAD"
        )
        self.assertEqual(again.status, "PASS", again.lines)
        self.assertEqual((self.root / CAP).read_bytes(), landed)
