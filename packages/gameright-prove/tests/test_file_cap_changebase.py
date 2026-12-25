from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapChangeBaseTestsBase  # noqa: E402,F401

class FileCapChangeBaseTests(FileCapChangeBaseTestsBase):
    def test_growth_without_a_claim_fails_against_the_base(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        # The working copy claims the growth with no raise
        # records under it: a working-copy judgement would
        # pass this; the change judgement must not.
        self._write_baseline([{"path": "src/big.py", "bytes": 180}])
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                line.startswith("GREW") and "src/big.py" in line
                for line in found.lines
            ),
            found.lines,
        )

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
        # defect — growth standing undeclared — with the same-act
        # declaration named as the build's step. The re-save is
        # never prescribed as the red's remedy, in either form.
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        for found in (
            file_cap(self.root),
            file_cap(self.root, change_base="HEAD"),
        ):
            self.assertEqual(found.status, "FAIL", found.lines)
            text = "\n".join(found.lines)
            self.assertIn("stands undeclared in this change", text)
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

    def test_new_debt_against_the_base_fails(self):
        self._base_with_debt()
        sized(self.root, "src/other.py", 150)
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                line.startswith("NEW") and "src/other.py" in line
                for line in found.lines
            ),
            found.lines,
        )
