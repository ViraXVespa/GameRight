"""The typed store (GR #1565): the chain's facts in typed
tables — issues, claims, deliveries, evaluations, and the
desk and component registries — answered by query, in the
journal's own database.

The specimens: a board record tables whole and reads back in
the sources' own shape with its claim standing folded in; a
claim's take and release are the table's rows, not a re-read
of comment text; a delivery is a row whose delivered mark is
the acknowledgement; an evaluation's outcome stands in the
store, refused and failed included; the drawn set derives
from the registry, never from an enumeration taken by hand.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.sources import CommentRecord, IssueRecord  # noqa: E402
from gameright.signal.typedstore import StoreBoard, TypedStore  # noqa: E402

R = "ViraXVespa/GameRight"
T0 = 1_000_000.0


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

    def test_claims_fold_from_comment_grammar(self):
        rec = record(9, comments=(
            CommentRecord(id="c1", author="ViraXVespa",
                          body="/claim\nAgent: seat-one\nRow: none — door:signal\nDate: 2026-12-20",
                          created_at=T0, updated_at=T0),
        ))
        self.store.table_issue_row(rec)
        self.store.table_issue_claims(rec, claim_via="comment")
        self.assertEqual(self.store.holders(R, 9), ["seat-one"])
        # The board reads the standing claim as the claimed
        # label — the comparison's grammar, answered by the
        # table.
        board = StoreBoard(self.store)
        self.assertIn("claimed", board.issue(R, 9).labels)

    def test_claim_release_ends_the_hold(self):
        rec = record(9, comments=(
            CommentRecord(id="c1", author="ViraXVespa",
                          body="/claim\nAgent: seat-one\nDate: 2026-12-20",
                          created_at=T0, updated_at=T0),
            CommentRecord(id="c2", author="ViraXVespa",
                          body="/release\nAgent: seat-one\nDate: 2026-12-20",
                          created_at=T0 + 10, updated_at=T0 + 10),
        ))
        self.store.table_issue_row(rec)
        self.store.table_issue_claims(rec, claim_via="comment")
        self.assertEqual(self.store.holders(R, 9), [])

    def test_label_board_claim_stands_from_the_label(self):
        rec = record(11, labels=("claimed",))
        self.store.table_issue_row(rec)
        self.store.table_issue_claims(rec, claim_via="label")
        self.assertEqual(len(self.store.standing_claims()), 1)
        rec2 = record(11, labels=())
        self.store.table_issue_claims(rec2, claim_via="label")
        self.assertEqual(self.store.standing_claims(), [])

    def test_comment_claim_tables_one_delivery_at_a_time(self):
        self.store.table_issue_row(record(12))
        self.store.table_comment_claim(
            R, 12, "/claim\nAgent: seat-two\nDate: 2026-12-20", "ViraXVespa", T0)
        self.assertEqual(self.store.holders(R, 12), ["seat-two"])
        self.store.table_comment_claim(
            R, 12, "an ordinary comment, no claim in it", "ViraXVespa", T0 + 1)
        self.assertEqual(self.store.holders(R, 12), ["seat-two"])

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
