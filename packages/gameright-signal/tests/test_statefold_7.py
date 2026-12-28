from __future__ import annotations
from statefoldkit import *  # noqa: F401,F403
import unittest
from gameright.signal import statefold  # noqa: E402
from statefoldkit import NOW, ev, record


class FlagStopTests(unittest.TestCase):
    """The flag stop (GR #1693): a stopped seat stands on
    the record as a named state — not working, not
    vanished — and its clearance closes the state. The
    specimen is the census's two frozen trees replayed in
    miniature: a stop, a span, a release, each transition
    read off the one record."""

    DESK = "GameRight desk"

    def started(self, worker, at, issue="GameRight#1693"):
        return ev("worker.started", at, worker=worker,
                  sub_contact=self.DESK, refs={"issue_ref": issue},
                  line="At work")

    def stopped(self, worker, at, species="review-checkpoint",
                act="the opening reads", tree="tree-1",
                issue="GameRight#1693"):
        return ev("worker.flag_stopped", at, worker=worker,
                  sub_contact=self.DESK,
                  refs={"issue_ref": issue, "species": species,
                        "act_blocked": act, "tree": tree},
                  line="Stopped on a flag")

    def cleared(self, worker, at, clearance="review-pass",
                owner_word="", issue="GameRight#1693"):
        refs = {"issue_ref": issue, "clearance": clearance}
        if owner_word:
            refs["owner_word"] = owner_word
        return ev("worker.flag_cleared", at, worker=worker,
                  sub_contact=self.DESK,
                  refs=refs,
                  line="Cleared")

    def test_two_frozen_trees_replayed_in_miniature(self):
        span = [
            self.started("seat-a", NOW - 3600),
            self.started("seat-b", NOW - 3500),
            self.stopped("seat-a", NOW - 3000,
                         species="review-checkpoint",
                         act="the opening reads", tree="tree-a"),
            self.stopped("seat-b", NOW - 2900, species="approval",
                         act="the push", tree="tree-b"),
        ]
        rec = record(span)
        a = rec["workers"][f"{self.DESK}|seat-a"]
        b = rec["workers"][f"{self.DESK}|seat-b"]
        # Mid-span: both seats stand stopped, named whole.
        self.assertTrue(a["open"])
        self.assertEqual(a["flagStop"], {
            "species": "review-checkpoint",
            "act": "the opening reads", "tree": "tree-a",
            "at": NOW - 3000})
        self.assertEqual(b["flagStop"]["species"], "approval")
        # The count names them as what they are: not
        # working, not vanished.
        self.assertEqual(rec["counts"]["workers"], 0)
        self.assertEqual(rec["counts"]["workersFlagStopped"], 2)
        self.assertEqual(rec["counts"]["workersStale"], 0)
        # Their work reads blocked under the stop.
        item = rec["items"]["GameRight#1693"]
        self.assertEqual(item["workLatest"]["type"],
                         "worker.flag_stopped")
        self.assertEqual(
            statefold.type_class(item["workLatest"]["type"]),
            "blocked")
        # The releases close both states; the seats stand
        # working again.
        rec = record(span + [
            self.cleared("seat-a", NOW - 600,
                         clearance="review-pass"),
            self.cleared("seat-b", NOW - 500,
                         clearance="re-seat", owner_word="given"),
        ])
        self.assertIsNone(
            rec["workers"][f"{self.DESK}|seat-a"]["flagStop"])
        self.assertIsNone(
            rec["workers"][f"{self.DESK}|seat-b"]["flagStop"])
        self.assertEqual(rec["counts"]["workers"], 2)
        self.assertEqual(rec["counts"]["workersFlagStopped"], 0)

    def test_a_finish_while_stopped_closes_the_state(self):
        rec = record([
            self.started("seat-a", NOW - 3600),
            self.stopped("seat-a", NOW - 3000),
            ev("worker.finished", NOW - 600, worker="seat-a",
               sub_contact=self.DESK,
               refs={"issue_ref": "GameRight#1693"}),
        ])
        worker = rec["workers"][f"{self.DESK}|seat-a"]
        self.assertFalse(worker["open"])
        self.assertIsNone(worker["flagStop"])
        self.assertEqual(rec["counts"]["workersFlagStopped"], 0)

    def test_a_fresh_start_clears_the_stop(self):
        # The re-seating's own proof: the seat's next start
        # is the resumption, and the stop does not stand
        # over the new work.
        rec = record([
            self.started("seat-a", NOW - 3600),
            self.stopped("seat-a", NOW - 3000),
            self.started("seat-a", NOW - 600),
        ])
        worker = rec["workers"][f"{self.DESK}|seat-a"]
        self.assertTrue(worker["open"])
        self.assertIsNone(worker["flagStop"])
        self.assertEqual(rec["counts"]["workers"], 1)

    def test_a_stop_with_no_start_stands_loose(self):
        # The silence class the state exists to name: the
        # seat's start never landed, and the stop stands
        # on the worker anyway — not working, not vanished.
        rec = record([self.stopped("seat-ghost", NOW - 300)])
        worker = rec["workers"][f"{self.DESK}|seat-ghost"]
        self.assertFalse(worker["open"])
        self.assertEqual(worker["flagStop"]["species"],
                         "review-checkpoint")
        self.assertEqual(worker["flagStop"]["tree"], "tree-1")

    def test_a_stopped_worker_never_ages_stale(self):
        # The head stands far past the stale age from both
        # workers' last movements: the silent unstopped
        # worker ages stale; the stopped one's silence is
        # its named state, and it stands counted stopped.
        rec = record([
            self.started("seat-stopped", NOW - 20000),
            self.stopped("seat-stopped", NOW - 19900),
            self.started("seat-silent", NOW - 19800),
            ev("worker.started", NOW - 60, worker="seat-head",
               sub_contact=self.DESK, refs={"issue_ref": "GameRight#1"}),
        ])
        stopped = rec["workers"][f"{self.DESK}|seat-stopped"]
        silent = rec["workers"][f"{self.DESK}|seat-silent"]
        self.assertFalse(stopped["stale"])
        self.assertTrue(silent["stale"])
        self.assertEqual(rec["counts"]["workersFlagStopped"], 1)
        self.assertEqual(rec["counts"]["workersStale"], 1)
        self.assertEqual(rec["counts"]["workers"], 1)

    def test_the_bounded_record_carries_the_stopped_worker(self):
        rec = record([
            self.started("seat-a", NOW - 3600),
            self.stopped("seat-a", NOW - 3000),
        ])
        bounded = statefold.bounded_record(rec)
        worker = bounded["workers"][f"{self.DESK}|seat-a"]
        self.assertEqual(worker["flagStop"]["act"],
                         "the opening reads")
        self.assertEqual(bounded["counts"]["workersFlagStopped"], 1)

    def test_a_stop_moves_a_patch(self):
        before = record([self.started("seat-a", NOW - 3600)])
        after = record([
            self.started("seat-a", NOW - 3600),
            self.stopped("seat-a", NOW - 3000),
        ])
        subjects, _removals = statefold.diff_records(before, after)
        self.assertIn(f"{self.DESK}|seat-a", subjects["workers"])
        self.assertEqual(
            subjects["workers"][f"{self.DESK}|seat-a"]["flagStop"]
            ["species"], "review-checkpoint")


if __name__ == "__main__":
    unittest.main()
