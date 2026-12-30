from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapChangeBaseTestsBase  # noqa: E402,F401

class FileCapChangeBaseTests(FileCapChangeBaseTestsBase):
    def test_a_deleted_baseline_fails(self):
        self._base_with_debt()
        (self.root / self.BASELINE).unlink()
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("disarms" in line for line in found.lines), found.lines
        )

    def test_an_introduced_baseline_is_judged_as_its_own_record(self):
        sized(self.root, "src/big.py", 150)
        self._commit_all("the tree before any baseline")
        self._write_baseline([{"path": "src/big.py", "bytes": 150}])
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        sized(self.root, "src/big.py", 180)
        # Issue #2841: growth beyond the introduced record is
        # measurement in the change form, as against any
        # anchor; the bare form keeps the chain's verdict.
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)

    def test_change_base_refusals(self):
        self._base_with_debt()
        found = file_cap(
            self.root, change_base="HEAD", save_baseline=self.BASELINE
        )
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields.get("error"), "change-base-with-save")
        found = file_cap(self.root, change_base="HEAD", baseline_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields.get("error"), "change-base-with-baseline-base"
        )
        found = file_cap(self.root, change_base="no-such-ref")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields.get("error"), "change-baseline-unreadable"
        )

    def test_dupe_growth_without_a_claim_is_measurement(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "    dupes: roots\n",
        )
        sized(self.root, "src/dup.py", 50)
        sized(self.root, "src/sub/dup.py", 50)
        self._write_baseline(
            [{"dupe": "dup.py", "paths": ["src/dup.py", "src/sub/dup.py"]}]
        )
        self._commit_all("a recorded dupe")
        sized(self.root, "src/other/dup.py", 50)
        # Issue #2841: the dupe's growth without a claim is
        # measurement in the change form — its DUPE-GREW line
        # stands, the head stands green; a claim covering it
        # stands as it always has (below).
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any(
                line.startswith("DUPE-GREW") for line in found.lines
            ),
            found.lines,
        )
        self._write_baseline(
            [
                {
                    "dupe": "dup.py",
                    "paths": [
                        "src/dup.py",
                        "src/other/dup.py",
                        "src/sub/dup.py",
                    ],
                    "raises": [
                        {
                            "from": ["src/dup.py", "src/sub/dup.py"],
                            "to": [
                                "src/dup.py",
                                "src/other/dup.py",
                                "src/sub/dup.py",
                            ],
                            "reason": "a third home, recorded",
                            "issue": "#873",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_umbrella_passes_the_change_base_through(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        # Issue #2841: the growth the umbrella's change form
        # judges is measurement — the check reads PASS through
        # the umbrella as it does standalone.
        found = prove_diff(self.root, timeout=60, change_base="HEAD")
        self.assertTrue(
            any("check file-cap: PASS" in line for line in found.lines),
            found.lines,
        )
        sized(self.root, "src/big.py", 50)
        found = prove_diff(self.root, timeout=60, change_base="HEAD")
        self.assertTrue(
            any("check file-cap: PASS" in line for line in found.lines),
            found.lines,
        )
