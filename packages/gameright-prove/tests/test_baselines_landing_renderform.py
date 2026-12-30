from baselineslandingkit import *  # noqa: F401,F403
from baselineslandingkit import LandingModeTestsBase  # noqa: F401

class RenderFormTests(LandingModeTestsBase):
    """Issue #1943: the derivation as a render invokes it —
    under a stood-down gate, beyond-claim growth is reported
    as a measurement and nothing is written; the save act
    on the same tree refuses as it always has, and a defect
    fails the render too."""

    RULESET = "checks:\n  file-cap:\n    gate: off\n"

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

    def test_uncovered_component_rise_still_refuses(self):
        # The other side of #1286's line: a component rise
        # the claims do not cover — here an unrecorded
        # member grown on the merged tree alone, beyond the
        # share it held in the fullest claim's total —
        # refuses for a pair exactly as before.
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
        sized(self.root, "src/c.py", 50)
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertTrue(
            any("component core would rise" in line
                for line in refused.lines),
            refused.lines,
        )
        standing = (self.root / CAP).read_text(encoding="utf-8")
        self.assertIn("<<<<<<<", standing)

    def test_band_claim_derives_at_landing_under_the_pair(self):
        # Issue #924: the claim stands inside the band — 420
        # recorded under a 560 cap — and the branch grows the
        # file inside the band, unbanked. The derivation keeps
        # the claim: growth beyond every claim refuses without
        # the pair, and banks under it at the measured size
        # with the raise recorded.
        write(self.root, "design/routes.yaml", BAND_ROUTES)
        sized(self.root, "src/signals.py", 420)
        write(
            self.root, CAP,
            json.dumps([{"path": "src/signals.py", "bytes": 420}]),
        )
        self._commit_all("base: signals.py claimed at 420 in the band")
        self._git("checkout", "-b", "branch-gale")
        sized(self.root, "src/signals.py", 549)
        self._commit_all("branch gale: signals.py grows in the band")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-gale", check=False
        )
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertEqual(self._records(CAP)["src/signals.py"]["bytes"], 420)
        banked = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD",
            allowance=("the gale growth earned its size", "#663"),
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        entry = self._records(CAP)["src/signals.py"]
        self.assertEqual(entry["bytes"], 549)
        self.assertEqual(
            entry["raises"],
            [{"from": 420, "to": 549,
              "reason": "the gale growth earned its size",
              "issue": "#663"}],
        )

class RenderRefusalSpeciesTests(LandingModeTestsBase):
    """Issue #2841: a render-form refusal names its species
    in the report's fields — the save's own error name — so
    the generated-surfaces verify read can adjudicate the
    raise alone as measurement in its change form. The
    refusal itself stands whole: the report still fails,
    and nothing is written."""

    def test_a_raise_refusal_names_its_species_in_the_fields(self):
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
            self.root, save=True, landing_with="MERGE_HEAD", render=True
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertEqual(
            refused.fields.get("file_cap_refusal"),
            "baseline-raise-refused",
        )
        self.assertEqual(self._records(CAP)["src/big.py"]["bytes"], 150)
