from provekit import *  # noqa: F401,F403
from provebasekit import LandingBaselineTestsBase  # noqa: E402,F401

class LandingBaselineTests(LandingBaselineTestsBase):
    def test_landing_with_an_unresolvable_ref_refuses_plainly(self):
        self._two_branch_docs_tree()
        before = (self.root / self.DOCS_BASELINE).read_bytes()
        found = self._docs_save(landing_with="no-such-ref")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields["error"], "landing-claims-unreadable"
        )
        self.assertTrue(
            any("no-such-ref" in line for line in found.lines),
            found.lines,
        )
        self.assertEqual(
            (self.root / self.DOCS_BASELINE).read_bytes(), before
        )

    # -- the file-cap fixture: sizes and dupes in one file ----

    def test_file_cap_landing_unions_size_and_dupe_claims(self):
        write(self.root, "scripts/big.py", "x" * 11_000)
        write(self.root, "scripts/x/tool.gd", "x" * 100)
        write(self.root, "scripts/y/tool.gd", "x" * 100)
        found = file_cap(
            self.root, save_baseline=self.CAP_BASELINE
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("base")
        self._git("checkout", "-b", "branch-a")
        write(self.root, "scripts/z/tool.gd", "x" * 100)
        found = file_cap(
            self.root,
            save_baseline=self.CAP_BASELINE,
            allow_raise=("tool.gd gains its third home", "#111"),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch A: a third tool.gd")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        write(self.root, "scripts/big.py", "x" * 12_000)
        found = file_cap(
            self.root,
            save_baseline=self.CAP_BASELINE,
            allow_raise=("big.py grew", "#222"),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch B: big.py grows")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land branch-b", "branch-b")
        self._git("checkout", "branch-a")
        self._git("merge", "--no-commit", "--no-ff", "main", check=False)
        found = file_cap(
            self.root,
            save_baseline=self.CAP_BASELINE,
            landing_with="MERGE_HEAD",
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["landing_with"], "MERGE_HEAD")
        records = self._records(self.CAP_BASELINE)
        self.assertEqual(
            records["scripts/big.py"],
            {
                "path": "scripts/big.py",
                "bytes": 12_000,
                "raises": [
                    {
                        "from": 11_000,
                        "to": 12_000,
                        "reason": "big.py grew",
                        "issue": "#222",
                    }
                ],
            },
        )
        self.assertEqual(
            records["tool.gd"],
            {
                "dupe": "tool.gd",
                "paths": [
                    "scripts/x/tool.gd",
                    "scripts/y/tool.gd",
                    "scripts/z/tool.gd",
                ],
                "raises": [
                    {
                        "from": [
                            "scripts/x/tool.gd",
                            "scripts/y/tool.gd",
                        ],
                        "to": [
                            "scripts/x/tool.gd",
                            "scripts/y/tool.gd",
                            "scripts/z/tool.gd",
                        ],
                        "reason": "tool.gd gains its third home",
                        "issue": "#111",
                    }
                ],
            },
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
