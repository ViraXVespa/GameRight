from statusstopcheckkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.statusstopcheck import run_stop_check
from statusstopcheckkit import (
    NOW,
    queue_rows,
    state_doc,
    write_record,
    write_tree,
)


def run(root: Path, data, **kwargs):
    kwargs.setdefault("now", NOW)
    record = write_record(root, data)
    return run_stop_check(record, root, **kwargs)


class RowsClaimTests(unittest.TestCase):
    def record(self):
        return {
            "stand_downs": [
                {
                    "subject": "The presentation's rows",
                    "act": "GR #1951, 2026-12-24",
                    "claims": [{"class": "rows"}],
                }
            ]
        }

    def test_a_row_past_its_seats_end_is_named(self):
        doc = state_doc(
            workers=[
                {
                    "name": "gr-1-a",
                    "standing": "open",
                    "current_item": "GameRight#1",
                }
            ],
            records=[
                {
                    "worker_name": "gr-1-a",
                    "outcome": "finished",
                    "finished_at": "2026-12-28T20:00:00Z",
                }
            ],
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, section = run(
                root, self.record(), rows_doc=doc, rows_source="fixture"
            )
        kinds = [
            defect["kind"]
            for claim in section["stand_downs"][0]["claims"]
            for defect in claim["defects"]
        ]
        self.assertIn("row-past-end", kinds)

    def test_a_row_whose_seat_still_stands_open_stands(self):
        doc = state_doc(
            workers=[
                {
                    "name": "gr-1-a",
                    "standing": "open",
                    "current_item": "GameRight#1",
                }
            ],
            records=[],
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, _section = run(
                root, self.record(), rows_doc=doc, rows_source="fixture"
            )
        self.assertEqual(found.status, "PASS")

    def test_no_serve_read_is_unverified_never_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, section = run(root, self.record())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")


class QueuesClaimTests(unittest.TestCase):
    def record(self, claim):
        return {
            "stand_downs": [
                {
                    "subject": "A parked lane",
                    "act": "GR #1405, 2026-12-22",
                    "claims": [claim],
                }
            ]
        }

    def test_the_named_parked_items_standing_held_stand(self):
        claim = {"class": "queues", "desk": "GameRight", "ids": [15, 16, 17]}
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, _section = run(
                root, self.record(claim),
                queue_rows=queue_rows(), queue_source="fixture",
            )
        self.assertEqual(found.status, "PASS")

    def test_a_parked_item_taken_is_live_work_in_the_lane(self):
        claim = {"class": "queues", "desk": "GameRight", "ids": [15, 18]}
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, section = run(
                root, self.record(claim),
                queue_rows=queue_rows(), queue_source="fixture",
            )
        kinds = [
            defect["kind"]
            for claim in section["stand_downs"][0]["claims"]
            for defect in claim["defects"]
        ]
        self.assertIn("live-work-in-stood-down-lane", kinds)

    def test_the_whole_lane_form_names_undeclared_staging(self):
        claim = {
            "class": "queues", "desk": "GameRight",
            "whole": True, "held": [15],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, section = run(
                root, self.record(claim),
                queue_rows=queue_rows(), queue_source="fixture",
            )
        kinds = [
            defect["kind"]
            for sd in section["stand_downs"]
            for claim in sd["claims"]
            for defect in claim["defects"]
        ]
        self.assertIn("undeclared-staging", kinds)
        self.assertIn("live-work-in-stood-down-lane", kinds)

    def test_no_handed_read_is_unverified(self):
        claim = {"class": "queues", "desk": "GameRight", "ids": [15]}
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            found, section = run(root, self.record(claim))
        self.assertEqual(section["state"], "unverified")

if __name__ == "__main__":
    unittest.main()
