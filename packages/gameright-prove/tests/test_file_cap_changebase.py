from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapChangeBaseTestsBase  # noqa: E402,F401

class FileCapChangeBaseTests(FileCapChangeBaseTestsBase):
    def test_growth_without_a_claim_is_measurement_against_the_base(self):
        # Issue #2841: growth the change does not declare is
        # measurement in the change form, not the head's
        # failure — claims are the weekly consolidation act's
        # to write, not a change's. The GREW line stands as
        # that act's working list and the head stands green.
        # (A working copy that *asserts* the grown size with
        # no raise record under it is a different shape: an
        # upward claim its records do not cover — a claims'-
        # form failure, standing in the claim specimens.)
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any(
                line.startswith("GREW") and "src/big.py" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(found.fields.get("unbaselined"), 1)

    def test_a_standing_population_of_stale_and_grown_entries_is_measurement(self):
        # Issue #2841, the acceptance's first specimen — the
        # DD #3155 shape: the standing population carries
        # stale and grown entries (128 stale claims stood on
        # that head) and the change itself is clean, carrying
        # no baseline edit and no claim. Judged in the change
        # form the head stands green, the movement reported
        # as the weekly act's working list.
        records = []
        for index in range(6):
            sized(self.root, f"src/file{index}.py", 150)
            records.append({"path": f"src/file{index}.py", "bytes": 150})
        self._write_baseline(records)
        self._commit_all("a standing population, baselined")
        for index in range(4):
            sized(self.root, f"src/file{index}.py", 120)
        sized(self.root, "src/file4.py", 190)
        sized(self.root, "src/file5.py", 190)
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields.get("stale"), 4)
        self.assertEqual(found.fields.get("unbaselined"), 2)
        # The same population in the bare form — the
        # acceptance's third specimen: the chain's verdict
        # stands as it stands today, a landing-act signal
        # on main.
        bare = file_cap(self.root)
        self.assertEqual(bare.status, "FAIL", bare.lines)

    def test_growth_covered_by_a_chained_claim_stands(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 180,
                    "raises": [
                        {
                            "from": 150,
                            "to": 180,
                            "reason": "recorded growth",
                            "issue": "#873",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_growth_with_an_unchained_claim_fails(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 180,
                    "raises": [
                        {
                            "from": 120,
                            "to": 180,
                            "reason": "a chain from nowhere",
                            "issue": "#873",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields.get("change_claim_problems"), 1)

    def test_failure_texts_name_the_defect_not_the_cure(self):
        # Issue #1243: a growth check's red reads as the change's
        # defect — growth standing undeclared. The re-save is
        # never prescribed as the red's remedy, in either form.
        # Issue #2841 carries the change form out of the red
        # altogether: its closing names the growth as
        # measurement for the weekly consolidation act, and
        # still prescribes no re-save in the change's course.
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        bare = file_cap(self.root)
        self.assertEqual(bare.status, "FAIL", bare.lines)
        text = "\n".join(bare.lines)
        self.assertIn("stands undeclared in this change", text)
        self.assertNotIn("pay the new debt down", text)
        self.assertNotIn(
            "gameright prove file-cap --save-baseline", text
        )
        change = file_cap(self.root, change_base="HEAD")
        self.assertEqual(change.status, "PASS", change.lines)
        text = "\n".join(change.lines)
        self.assertIn("is measurement, not this", text)
        self.assertIn("weekly", text)
        self.assertNotIn("pay the new debt down", text)
        self.assertNotIn(
            "gameright prove file-cap --save-baseline", text
        )

    def test_a_shrinks_closing_names_the_banking_step(self):
        # Issue #1243, the stale leg of the same cure: a shrink's
        # closing names where the banking belongs — the change
        # that made it, or the landing — not a cure after a red.
        self._base_with_debt()
        sized(self.root, "src/big.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        text = "\n".join(found.lines)
        self.assertIn("A shrink stands unbanked", text)
        self.assertNotIn("pay the new debt down", text)

    def test_shrink_is_reported_and_never_taxed(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 50)
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("banks at landing" in line for line in found.lines),
            found.lines,
        )

    def test_new_debt_against_the_base_is_measurement(self):
        # Issue #2841: a change's own new over-cap file is
        # measurement on a change, on the design's words — its
        # NEW line stands as the weekly consolidation act's
        # working list, whose value review and cut are the
        # cure; the head stands green.
        self._base_with_debt()
        sized(self.root, "src/other.py", 150)
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any(
                line.startswith("NEW") and "src/other.py" in line
                for line in found.lines
            ),
            found.lines,
        )
