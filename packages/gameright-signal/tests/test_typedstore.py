"""The typed store (GR #1565): the chain's facts in typed
tables — issues, deliveries, evaluations, and the desk
and component registries — answered by query, in the
journal's own database.

The specimens: a board record tables whole and reads back
in the sources' own shape; claim standing is NOT among
the tables (GR #1729) — it is the journal's derivation,
and the store's holders answer reads that derivation in
the same database, so a board record's claim comments
table nothing and a worker's start on the issue is what
stands the claim; a delivery is a row whose delivered
mark is the acknowledgement; an evaluation's outcome
stands in the store, refused and failed included; the
drawn set derives from the registry, never from an
enumeration taken by hand.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.sources import CommentRecord, IssueRecord  # noqa: E402
from gameright.signal.typedstore import StoreBoard, TypedStore  # noqa: E402

R = "ViraXVespa/GameRight"
T0 = 1_000_000.0


def worker_event(kind: str, at: float, number: int, worker: str):
    return make_event(
        kind, occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"test:{kind}:{number}:{worker}:{at}",
        ingress="test", repo="GameRight", worker=worker,
        sub_contact="GameRight",
        refs={"issue_ref": f"GameRight#{number}"},
        summary=f"GameRight#{number} {kind}",
    )


def record(number: int, **kw) -> dict:
    base = IssueRecord(repo=R, number=number, title=f"issue {number}",
                       state="open", **kw)
    return base.record_dict()


class TypedStoreTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.store = TypedStore(Path(self._tmpdir.name) / "journal.db")

    def tearDown(self):
        self.store.close()
        self._tmpdir.cleanup()

    def test_issue_row_reads_back_in_record_shape(self):
        self.store.table_issue_row(record(
            7, labels=("priority:high",), body="the standing body"))
        got = self.store.issue_record(R, 7)
        self.assertIsNotNone(got)
        self.assertEqual(got.title, "issue 7")
        self.assertEqual(got.state, "open")
        self.assertEqual(got.body, "the standing body")
        self.assertIn("priority:high", got.labels)
        label_rows = self.store._db.execute(
            "SELECT label FROM typed_issue_labels WHERE repo = ? AND number = ?",
            (R, 7),
        ).fetchall()
        self.assertEqual([row[0] for row in label_rows], ["priority:high"])

    def test_board_text_tables_no_claim(self):
        # GR #1729: a board record's claim comments are not
        # folded into any table — claim standing is the
        # journal's derivation, and the boundary tables the
        # issue row alone.
        rec = record(9, comments=(
            CommentRecord(id="c1", author="ViraXVespa",
                          body="/claim\nAgent: seat-one\nRow: none — door:signal\nDate: 2026-12-20",
                          created_at=T0, updated_at=T0),
        ))
        self.store.table_issue_row(rec)
        self.assertEqual(self.store.holders(R, 9), [])
        self.assertEqual(self.store.standing_claims(), [])

    def test_holders_answer_from_the_journal_derivation(self):
        # The claim stands when the journal's triggering
        # event lands — a worker's start on the issue,
        # appended to the journal this store shares its
        # database with — and the store's holders answer
        # reads the derivation's rows, in this store's
        # full-name repo form.
        self.store.table_issue_row(record(9))
        journal = SqliteJournal(Path(self._tmpdir.name) / "journal.db")
        try:
            journal.append(worker_event("worker.started", T0, 9, "seat-one"))
            self.assertEqual(self.store.holders(R, 9), ["seat-one"])
            self.assertEqual(
                self.store.standing_claims(), [(R, 9, "seat-one")])
            # The board reads the standing claim as the
            # claimed label — the comparison's grammar,
            # answered by the derivation.
            board = StoreBoard(self.store)
            self.assertIn("claimed", board.issue(R, 9).labels)
            journal.append(
                worker_event("worker.finished", T0 + 10, 9, "seat-one"))
            self.assertEqual(self.store.holders(R, 9), [])
        finally:
            journal.close()

    def test_delivery_is_a_row_and_the_mark_is_the_ack(self):
        self.store.register_desk("GameRight", "chat-123")
        first = self.store.add_delivery(
            desk="GameRight", kind="staffing.wake", summary="a wake",
            refs={"feed": "job-failed"}, at=T0)
        second = self.store.add_delivery(
            desk="GameRight", kind="staffing.understaffed", summary="a gap",
            refs={}, at=T0 + 1)
        rows = self.store.undelivered("GameRight")
        self.assertEqual([r["id"] for r in rows], [first, second])
        self.assertEqual(rows[0]["chat_id"], "chat-123")
        self.assertEqual(self.store.mark_delivered([first], T0 + 2), 1)
        self.assertEqual([r["id"] for r in self.store.undelivered("GameRight")],
                         [second])
        # A second ack of the same row marks nothing — the
        # mark is the state, read back, not a counter.
        self.assertEqual(self.store.mark_delivered([first], T0 + 3), 0)

    def test_evaluations_stand_including_refusals(self):
        self.assertIsNone(self.store.last_evaluation("staffing"))
        self.store.record_evaluation(
            "staffing", at=T0, outcome="refused",
            detail="2 dead letters", dead_letters=2)
        last = self.store.last_evaluation("staffing")
        self.assertEqual(last["outcome"], "refused")
        self.assertEqual(last["dead_letters"], 2)
        self.assertEqual(self.store.unreadable_rows("staffing"), 2)
        self.store.record_evaluation("staffing", at=T0 + 5, outcome="ok")
        self.assertEqual(self.store.last_evaluation("staffing")["outcome"], "ok")

    def test_drawn_set_derives_from_the_registry(self):
        self.store.seed_components()
        self.store.register_desk("GameRight", "chat-123")
        drawn = self.store.drawn_set()
        names = {c["name"] for c in drawn["components"]}
        # GR #1560's carried inventory: the deployment
        # updater and the publish door stand in the set, and
        # the staffing derivation stands in its re-derived
        # form.
        self.assertIn("deployment-updater", names)
        self.assertIn("publish-door", names)
        self.assertIn("staffing-evaluation", names)
        self.assertIn("wake-delivery", names)
        self.assertEqual(drawn["desks"],
                         [{"desk": "GameRight", "chat_id": "chat-123"}])

    def test_store_board_states_only_what_the_store_carries(self):
        board = StoreBoard(self.store)
        self.assertEqual(board.issues(R), [])
        self.assertEqual(board.prs(R), [])
        self.assertIsNone(board.pr(R, 1))
        self.assertTrue(self.store.issues_table_empty(R))
        self.store.table_issue_row(record(3))
        self.assertFalse(self.store.issues_table_empty(R))


if __name__ == "__main__":
    unittest.main()
