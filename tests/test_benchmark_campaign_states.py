from __future__ import annotations
from benchmarkcampaignkit import *  # noqa: F401,F403
import unittest
from benchmarkcampaignkit import CampaignFixture, USAGE_1, _deposit


class StateDerivationTests(CampaignFixture):
    def test_each_state_derives_from_the_tree(self):
        record = self.derive()
        cells = self.cells_by_key(record)
        self.assertEqual(cells["without/a/run-1"]["state"], "complete")
        self.assertEqual(cells["without/a/run-2"]["state"],
                         "started-unfinished")
        self.assertIn("no usage record",
                      cells["without/a/run-2"]["owed_why"])
        self.assertEqual(cells["with-full/a/run-1"]["state"],
                         "not-started")
        self.assertIn("no run tree",
                      cells["with-full/a/run-1"]["owed_why"])
        self.assertEqual(record["counts"]["complete"], 2)
        self.assertEqual(record["counts"]["started_unfinished"], 1)
        self.assertEqual(record["counts"]["not_started"], 1)

    def test_malformed_tree_is_a_gap_not_a_class(self):
        record = self.derive()
        self.assertNotIn("without/b/run-1", self.cells_by_key(record))
        self.assertEqual(len(record["gaps"]), 1)
        gap = record["gaps"][0]
        self.assertEqual(gap["cell"], "without/b/run-1")
        self.assertIn("not a tree", gap["gap"])

    def test_undeclared_trees_are_listed_never_classed(self):
        record = self.derive()
        self.assertIn(
            "runs/open-rpg-guard/with-simple/a/invalid-untrusted-deadbeef",
            record["undeclared"])
        # the parked tree's contents ride under its own listing
        self.assertNotIn(
            "runs/open-rpg-guard/with-simple/a/"
            "invalid-untrusted-deadbeef/partial.txt",
            record["undeclared"])
        self.assertEqual(record["other_subjects"], ["microverse"])

    def test_note_rides_beside_the_derived_state(self):
        record = self.derive(
            notes={"without/a/run-2": "stopped: quota spent"})
        cell = self.cells_by_key(record)["without/a/run-2"]
        self.assertEqual(cell["state"], "started-unfinished")
        self.assertEqual(cell["note"], "stopped: quota spent")
        # the derived owed-why is the record's, not the note's
        self.assertIn("no usage record", cell["owed_why"])


class GapShapeTests(CampaignFixture):
    def test_usage_record_without_a_tree_is_a_gap(self):
        _deposit(self.root, "with-full", "a", 1, "usage.json", USAGE_1)
        record = self.derive()
        gaps = {g["cell"]: g["gap"] for g in record["gaps"]}
        self.assertIn("with-full/a/run-1", gaps)
        self.assertIn("no run tree", gaps["with-full/a/run-1"])

    def test_unreadable_usage_record_is_a_gap(self):
        path = (self.root / "runs" / "open-rpg-guard" / "without"
                / "a" / "run-2.usage.json")
        path.write_text("{not json", encoding="utf-8")
        record = self.derive()
        gaps = {g["cell"]: g["gap"] for g in record["gaps"]}
        self.assertIn("without/a/run-2", gaps)
        self.assertIn("cannot be read into figures",
                      gaps["without/a/run-2"])

    def test_empty_tree_directory_is_a_gap(self):
        empty = (self.root / "runs" / "open-rpg-guard" / "with-full"
                 / "a" / "run-1")
        empty.mkdir(parents=True)
        record = self.derive()
        gaps = {g["cell"]: g["gap"] for g in record["gaps"]}
        self.assertIn("with-full/a/run-1", gaps)
        self.assertIn("empty directory", gaps["with-full/a/run-1"])

    def test_missing_check_env_deposit_blocks_only_the_row(self):
        deposit = (self.root / "runs" / "open-rpg-guard" / "with-simple"
                   / "a" / "run-1.check-env.json")
        deposit.unlink()
        record = self.derive(verdicts={"with-simple/a/run-1": "yes"})
        cell = self.cells_by_key(record)["with-simple/a/run-1"]
        self.assertEqual(cell["state"], "complete")
        self.assertFalse(cell["row_appended"])
        self.assertIn("check-env evidence", cell["row_blocker"])


if __name__ == "__main__":
    unittest.main()
