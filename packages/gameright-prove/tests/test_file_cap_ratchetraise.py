from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapRaiseRatchetTestsBase  # noqa: E402,F401

class FileCapRaiseRatchetTests(FileCapRaiseRatchetTestsBase):
    def test_the_record_survives_a_later_resave_and_a_shrink(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        self.assertEqual(
            self._save(allow_raise=("recorded growth", "#472")).status,
            "PASS",
        )
        sized(self.root, "src/big.py", 13_006)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        (record,) = self._records()
        self.assertEqual(record["bytes"], 13_006)
        self.assertEqual(len(record["raises"]), 1)
        self.assertEqual(record["raises"][0]["to"], 15_006)

    def test_an_old_record_does_not_license_a_second_raise(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        self.assertEqual(
            self._save(allow_raise=("recorded growth", "#472")).status,
            "PASS",
        )
        sized(self.root, "src/big.py", 18_006)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(self._records()[0]["bytes"], 15_006)

    def test_a_new_dupe_is_refused_and_a_grown_dupe_too(self):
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
        self.assertEqual(self._save().status, "PASS")
        before = self._baseline_text()
        sized(self.root, "src/other/dup.py", 50)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("dup.py" in line for line in found.lines), found.lines
        )
        self.assertEqual(self._baseline_text(), before)
        found = self._save(allow_raise=("a third home, recorded", "#472"))
        self.assertEqual(found.status, "PASS", found.lines)
        (dupe,) = [r for r in self._records() if "dupe" in r]
        self.assertEqual(
            dupe["raises"],
            [
                {
                    "from": ["src/dup.py", "src/sub/dup.py"],
                    "to": [
                        "src/dup.py",
                        "src/other/dup.py",
                        "src/sub/dup.py",
                    ],
                    "reason": "a third home, recorded",
                    "issue": "#472",
                }
            ],
        )

    # -- the base check: the standing baseline against a git ref --




    def test_base_check_catches_a_hand_raised_entry(self):
        self._git_tree()
        sized(self.root, "src/big.py", 15_006)
        self._write_baseline([{"path": "src/big.py", "bytes": 12_006}])
        self._commit_all("standing debt, baselined")
        self._write_baseline([{"path": "src/big.py", "bytes": 15_006}])
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "src/big.py" in line and "12006" in line and "15006" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_base_check_accepts_a_recorded_raise(self):
        self._git_tree()
        sized(self.root, "src/big.py", 15_006)
        self._write_baseline([{"path": "src/big.py", "bytes": 12_006}])
        self._commit_all("standing debt, baselined")
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 15_006,
                    "raises": [
                        {
                            "from": 12_006,
                            "to": 15_006,
                            "reason": "recorded growth",
                            "issue": "#472",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_base_check_refuses_an_edited_record(self):
        self._git_tree()
        sized(self.root, "src/big.py", 15_006)
        record = {
            "from": 12_006,
            "to": 15_006,
            "reason": "recorded growth",
            "issue": "#472",
        }
        self._write_baseline(
            [{"path": "src/big.py", "bytes": 15_006, "raises": [record]}]
        )
        self._commit_all("a recorded raise")
        edited = dict(record, reason="rewritten after the fact")
        self._write_baseline(
            [{"path": "src/big.py", "bytes": 15_006, "raises": [edited]}]
        )
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("append-only" in line for line in found.lines), found.lines
        )

    def test_base_check_refuses_a_record_with_no_move_under_it(self):
        self._git_tree()
        sized(self.root, "src/big.py", 12_006)
        self._write_baseline([{"path": "src/big.py", "bytes": 12_006}])
        self._commit_all("standing debt, baselined")
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 12_006,
                    "raises": [
                        {
                            "from": 12_006,
                            "to": 15_006,
                            "reason": "banked ahead of the growth",
                            "issue": "#472",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("never ahead of it" in line for line in found.lines),
            found.lines,
        )

    def test_base_check_with_an_unreadable_ref_fails_plainly(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        found = file_cap(self.root, baseline_base="no-such-ref")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("could not be read" in line for line in found.lines),
            found.lines,
        )

    def test_base_check_ignores_a_baseline_that_did_not_stand_at_the_ref(
        self,
    ):
        self._git_tree()
        sized(self.root, "src/big.py", 12_006)
        self._commit_all("the tree before any baseline")
        self.assertEqual(self._save().status, "PASS")
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
