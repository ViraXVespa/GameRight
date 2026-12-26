from __future__ import annotations
from standingkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.journal import SqliteJournal  # noqa: E402
from standingkit import NOW, event


class FlagStopStandingTests(unittest.TestCase):
    """The flag stop on the standing rows (GR #1693): the
    filing's proof — a seat stopped on a flag in a staged
    act stands on the record as stopped-on-flag in the
    same minute, from the projection's rows; its clearance
    event closes the state and the read-back agrees; the
    specimen is the census's frozen tree replayed in
    miniature (a stop, a span, a release), each transition
    read off the one projection."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self._tmpdir.name) / "journal.db"
        self.journal = SqliteJournal(self.path)

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def test_stop_span_release_read_off_the_projection(self):
        j = self.journal
        j.append(event(
            "f1", "worker.started", NOW - 3600, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693"},
            summary="worker started", line="At work"))
        # The stop, read back in the same minute it lands.
        j.append(event(
            "f2", "worker.flag_stopped", NOW - 60, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "species": "review-checkpoint",
                  "act_blocked": "the opening reads",
                  "tree": "seat-1693-flag-signal"},
            summary="worker stopped on a flag",
            line="Stopped on a review checkpoint"))
        _head, record = j.standing_record(NOW)
        worker = record["workers"]["GameRight desk|seat-a"]
        self.assertTrue(worker["open"])
        self.assertEqual(worker["flagStop"], {
            "species": "review-checkpoint",
            "act": "the opening reads",
            "tree": "seat-1693-flag-signal", "at": NOW - 60})
        # Not working, not vanished: the count names it.
        self.assertEqual(record["counts"]["workers"], 0)
        self.assertEqual(record["counts"]["workersFlagStopped"], 1)
        self.assertFalse(worker["stale"])
        # The clearance closes the state; the read-back
        # agrees.
        j.append(event(
            "f3", "worker.flag_cleared", NOW - 30, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "clearance": "review-pass"},
            summary="flag stop cleared", line="Cleared"))
        _head, record = j.standing_record(NOW)
        worker = record["workers"]["GameRight desk|seat-a"]
        self.assertIsNone(worker["flagStop"])
        self.assertEqual(record["counts"]["workers"], 1)
        self.assertEqual(record["counts"]["workersFlagStopped"], 0)

    def test_a_prime_rederives_the_stop_from_the_log(self):
        # The prime is the append path's own derivation
        # replayed: a primed journal's stop rows are the
        # rows its appends built, by construction.
        j = self.journal
        j.append(event(
            "p1", "worker.started", NOW - 3600, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693"},
            summary="worker started"))
        j.append(event(
            "p2", "worker.flag_stopped", NOW - 60, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "species": "approval",
                  "act_blocked": "the push",
                  "tree": "seat-1693-flag-signal"},
            summary="worker stopped on a flag"))
        _head, before = j.standing_record(NOW)
        from gameright.signal import standing
        standing.prime(j._db, postgres=False)
        _head, after = j.standing_record(NOW)
        self.assertEqual(
            after["workers"]["GameRight desk|seat-a"]["flagStop"],
            before["workers"]["GameRight desk|seat-a"]["flagStop"])
        self.assertEqual(after["counts"]["workersFlagStopped"], 1)

    def test_a_stop_with_no_start_stands_on_the_rows(self):
        j = self.journal
        j.append(event(
            "g1", "worker.flag_stopped", NOW - 60,
            worker="seat-ghost", sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "species": "approval",
                  "act_blocked": "the first read",
                  "tree": "tree-ghost"},
            summary="worker stopped on a flag"))
        _head, record = j.standing_record(NOW)
        worker = record["workers"]["GameRight desk|seat-ghost"]
        self.assertFalse(worker["open"])
        self.assertEqual(worker["flagStop"]["species"], "approval")
        self.assertEqual(worker["flagStop"]["tree"], "tree-ghost")

    def test_a_finish_closes_the_stop_on_the_rows(self):
        j = self.journal
        j.append(event(
            "c1", "worker.started", NOW - 3600, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693"},
            summary="worker started"))
        j.append(event(
            "c2", "worker.flag_stopped", NOW - 3000, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "species": "review-checkpoint",
                  "act_blocked": "the reads", "tree": "tree-1"},
            summary="worker stopped on a flag"))
        j.append(event(
            "c3", "worker.finished", NOW - 60, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693"},
            summary="worker finished"))
        _head, record = j.standing_record(NOW)
        worker = record["workers"]["GameRight desk|seat-a"]
        self.assertFalse(worker["open"])
        self.assertIsNone(worker["flagStop"])
        self.assertEqual(record["counts"]["workersFlagStopped"], 0)


if __name__ == "__main__":
    unittest.main()
