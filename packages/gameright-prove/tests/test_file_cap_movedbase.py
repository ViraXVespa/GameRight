from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapMovedBaseTestsBase  # noqa: E402,F401

class FileCapMovedBaseTests(FileCapMovedBaseTestsBase):
    def test_a_claim_written_against_an_older_base_still_covers(self):
        self._diverged_base()
        self._claim(
            250,
            [
                self.R0,
                {
                    "from": 150,
                    "to": 250,
                    "reason": "this change's growth, declared",
                    "issue": "#1243",
                },
            ],
        )
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_a_record_removed_since_the_merge_base_still_fails(self):
        self._diverged_base()
        self._claim(
            250,
            [
                {
                    "from": 150,
                    "to": 250,
                    "reason": "this change's growth, declared",
                    "issue": "#1243",
                }
            ],
        )
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("merge base" in line for line in found.lines),
            found.lines,
        )

    def test_a_chain_from_no_waypoint_still_fails(self):
        self._diverged_base()
        self._claim(
            250,
            [
                self.R0,
                {
                    "from": 120,
                    "to": 250,
                    "reason": "a chain from nowhere",
                    "issue": "#1243",
                },
            ],
        )
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields.get("change_claim_problems"), 1)

    def test_a_malformed_record_still_fails(self):
        self._diverged_base()
        self._claim(
            250,
            [
                self.R0,
                {
                    "from": 150,
                    "to": 250,
                    "reason": "",
                    "issue": "#1243",
                },
            ],
        )
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("cannot stand" in line for line in found.lines),
            found.lines,
        )

    def test_undeclared_growth_still_fails_against_a_moved_base(self):
        self._diverged_base()
        sized(self.root, "src/big.py", 250)
        self._commit_all("the change, claiming nothing")
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                line.startswith("GREW") and "src/big.py" in line
                for line in found.lines
            ),
            found.lines,
        )
