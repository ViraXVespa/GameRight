from __future__ import annotations
from assignerkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.assigner import (  # noqa: E402
    FORM_COMPARED, FORM_COMPUTED, KIND,
    PoolIssue, Reading, bar_for, compare_dispatch, computed_event,
    compared_event, compute_shadow, parse_standing_order,
    read_declaration,
)
from gameright.signal.conventions import Successor  # noqa: E402
from gameright.signal.journal import open_journal  # noqa: E402
from gameright.signal.router import ORCHESTRATOR  # noqa: E402
from assignerkit import NOW, QUEUE_RECORD, board, issue, shadow


class JournalTests(unittest.TestCase):
    def test_computed_and_compared_read_back(self):
        record = shadow(board(issue(10), issue(11), issue(12)), [12],
                        declaration=Successor(target="#11"))
        event, signals = computed_event(record, "GameRight")
        self.assertEqual(event.type, KIND)
        self.assertEqual(event.refs["form"], FORM_COMPUTED)
        self.assertEqual(event.refs["assigned"], 11)
        self.assertEqual({s.receiver for s in signals},
                         {"GameRight", ORCHESTRATOR})
        comparison = compare_dispatch(record, 11)
        event2, _ = compared_event(record, comparison, "GameRight", NOW + 60)
        self.assertEqual(event2.refs["form"], FORM_COMPARED)
        self.assertEqual(event2.refs["verdict"], "agreement")
        with tempfile.TemporaryDirectory() as td:
            journal = open_journal(str(Path(td) / "journal.jsonl"))
            journal.append(event)
            journal.append(event2)
            read = journal.read()
        carried = [ev for _seq, ev in read.events if ev.type == KIND]
        self.assertEqual(len(carried), 2)
        self.assertEqual(carried[0].refs["assigned"], 11)
        self.assertEqual(
            carried[0].refs["inputs"]["queue_record"], QUEUE_RECORD)
        self.assertEqual(carried[0].refs["declaration"]["candidate"], 11)
        self.assertEqual(carried[1].refs["verdict"], "agreement")

    def test_unassigned_event_names_both_bars(self):
        record = shadow(board(issue(10), issue(11, held_by="A")), [11])
        event, _ = computed_event(record, "GameRight")
        self.assertIsNone(event.refs["assigned"])
        self.assertIn("no successor declaration", event.summary)
        self.assertIn("held by A", event.summary)


if __name__ == "__main__":
    unittest.main()
