from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
from gameright.signal.worktreepool import PoolChange  # noqa: E402
from domainwritekit import REPO


class DomainWritePostgres_part5:
    def test_underivable_desk_lands_parentless_and_mints_nothing(self):
        # A sub_contact naming no standing row derives
        # nothing: the worker lands as its own root, and no
        # row is minted for the name it carried.
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="No Such Desk", door="signal.ingress",
            refs={"issue_ref": "", "parent": ""}, label="x")
        self.writer.worker_event(started)
        self.assertIsNone(self._one(
            "SELECT parent_id FROM workers WHERE name = 'gr-seat-a'")[0])
        self.assertEqual(self._count("workers"), 1)
        # And a start naming no desk at all the same.
        started = self._worker_event(
            "worker.started", 1100.0, worker="gr-seat-b",
            sub_contact="", door="signal.ingress",
            refs={"issue_ref": "", "parent": ""}, label="x")
        self.writer.worker_event(started)
        self.assertIsNone(self._one(
            "SELECT parent_id FROM workers WHERE name = 'gr-seat-b'")[0])

    def test_retired_desk_stamp_reads_as_the_standing_name(self):
        # The fold's canonicalization, in the writer: a
        # stamp in a retired name joins the standing root.
        root = self._desk_root("DepthDriver")
        started = self._worker_event(
            "worker.started", 1000.0, worker="dd-seat-a",
            sub_contact="DepthDriver HQ", door="signal.ingress",
            refs={"issue_ref": "", "parent": ""}, label="x")
        self.writer.worker_event(started)
        self.assertEqual(
            self._one("SELECT parent_id FROM workers"
                      " WHERE name = 'dd-seat-a'")[0], root)

    def test_parentless_seat_joins_its_desk_at_its_next_write(self):
        # A seat that landed parentless — its desk's root
        # stood nowhere when it started — joins the desk
        # when a later write carries the derivation: a
        # repeated start fills the standing NULL parent,
        # and a finish joins a seat that never re-started.
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-late",
            sub_contact="GameRight", door="signal.write",
            refs={"issue_ref": "", "parent": ""}, label="x")
        self.writer.worker_event(started)
        self.assertIsNone(self._one(
            "SELECT parent_id FROM workers WHERE name = 'gr-seat-late'")[0])
        root = self._desk_root()
        self.writer.worker_event(self._worker_event(
            "worker.started", 1100.0, worker="gr-seat-late",
            sub_contact="GameRight", door="signal.write",
            refs={"issue_ref": "", "parent": ""}, label="x"))
        self.assertEqual(
            self._one("SELECT parent_id FROM workers"
                      " WHERE name = 'gr-seat-late'")[0], root)
        # The finish's road, for a seat that never re-started.
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-quiet",
            sub_contact="DepthDriver", door="signal.write",
            refs={"issue_ref": "", "parent": ""}, label="x"))
        dd_root = self._desk_root("DepthDriver")
        self.writer.worker_event(self._worker_event(
            "worker.finished", 2000.0, worker="gr-seat-quiet",
            sub_contact="DepthDriver", door="signal.write",
            refs={"issue_ref": "", "parent": "", "proof_ref": "done"}))
        row = self._one(
            "SELECT parent_id, standing FROM workers"
            " WHERE name = 'gr-seat-quiet'")
        self.assertEqual(row, (dd_root, "finished"))

    def test_flag_stop_writes_and_clears(self):
        stopped = self._worker_event(
            "worker.flag_stopped", 1500.0, worker="gr-seat-a",
            sub_contact="GameRight",
            refs={"issue_ref": "", "parent": "", "species": "approval",
                  "act_blocked": "the push", "tree": "seat/tree"})
        writes = self.writer.worker_event(stopped)
        self.assertEqual(writes, ["flag_stop.written", "wake.worker-stopped"])
        self.writer.worker_event(stopped)  # redelivery: no second row
        self.assertEqual(self._count("flag_stops"), 1)
        self.assertEqual(self._count("wake_entries"), 1)
        cleared = self._worker_event(
            "worker.flag_cleared", 1600.0, worker="gr-seat-a",
            sub_contact="GameRight",
            refs={"issue_ref": "", "parent": "",
                  "clearance": "re-seat", "owner_word": "given"})
        writes = self.writer.worker_event(cleared)
        # The managed hold's release (GR #2245): the
        # clearance stamps its form on the row — a stop
        # closes only on a clearance the record holds —
        # and lands as a wake in the same act, carrying
        # the form, for the seat's owning desk. The
        # record that the owner's word was given stamps
        # beside the form (GR #2277): her word is the
        # authority the clearance answers to, not a
        # form of its own, and the wake carries both.
        self.assertEqual(
            writes, ["flag_stop.cleared", "wake.flag-clearance"])
        row = self._one(
            "SELECT cleared_at, clearance, owner_word"
            " FROM flag_stops")
        self.assertIsNotNone(row[0])
        self.assertEqual(row[1], "re-seat")
        self.assertEqual(row[2], "given")
        self.assertEqual(self._count("wake_entries"), 2)
        self.assertEqual(
            self._one(
                "SELECT refs ->> 'form' FROM wake_entries"
                " ORDER BY id DESC LIMIT 1")[0],
            "flag-clearance")
        self.assertEqual(
            self._one(
                "SELECT refs ->> 'clearance' FROM wake_entries"
                " ORDER BY id DESC LIMIT 1")[0],
            "re-seat")
        self.assertEqual(
            self._one(
                "SELECT refs ->> 'owner_word' FROM wake_entries"
                " ORDER BY id DESC LIMIT 1")[0],
            "given")

    def test_resource_transitions_progress_one_row(self):
        self._seed_issue()
        writes = self.writer.resource_transition(
            "heavy-cpu", self._record(), "queued")
        self.assertEqual(writes, ["resource.queued"])
        # A redelivered queued act stands the same row.
        self.writer.resource_transition("heavy-cpu", self._record(), "queued")
        self.assertEqual(self._count("resource_queue"), 1)
        writes = self.writer.resource_transition(
            "heavy-cpu",
            self._record(status="running",
                         started_at="2026-12-22T08:01:00-06:00"),
            "started")
        self.assertEqual(writes, ["resource.started"])
        writes = self.writer.resource_transition(
            "heavy-cpu",
            self._record(status="finished", exit_code=0,
                         finished_at="2026-12-22T08:09:00-06:00",
                         finished_at_epoch=1766400000.0),
            "finished")
        self.assertEqual(writes, ["resource.finished"])
        row = self._one(
            "SELECT queue, kind, state, started_at IS NOT NULL,"
            " finished_at IS NOT NULL FROM resource_queue")
        self.assertEqual(row, ("heavy-cpu", "suite", "finished", True, True))

    def test_resource_started_without_a_standing_row_writes_nothing(self):
        writes = self.writer.resource_transition(
            "gpu", self._record(**{"class": "gpu"}), "started")
        self.assertEqual(writes, ["resource.no_standing_row"])
        self.assertEqual(self._count("resource_queue"), 0)

    def test_resource_refusal_is_its_own_row(self):
        writes = self.writer.resource_transition(
            "gpu", self._record(**{"class": "gpu", "status": "refused"}),
            "refused", reason="the class is not declared")
        self.assertEqual(writes, ["resource.refused"])
        row = self._one("SELECT state, error FROM resource_queue")
        self.assertEqual(row, ("refused", "the class is not declared"))

    def test_worktree_movements_take_and_retire(self):
        self._seed_issue()
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.system",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""}, label="x")
        self.writer.worker_event(started)
        change = PoolChange(action="prepared", repo=REPO,
                            path="/trees/pool-1", base="a435ecfe", at=900.0)
        writes = self.writer.worktree_movement(change)
        self.assertEqual(writes, ["worktree.prepared"])
        self.writer.worktree_movement(change)  # redelivery: one entry
        self.assertEqual(self._count("worktree_queue"), 1)
        # The job link is the Job's own act's statement
        # (GR #3191, on GR #3182's verdict): the Job
        # the started event opened names the row it
        # holds, in the assignment draw's form, before
        # the take — the assigned act honors that link
        # and no ambient other.
        row_id = self._one(
            "SELECT id FROM worktree_queue"
            " WHERE path = '/trees/pool-1'")[0]
        job_id = self._one("SELECT id FROM work_records")[0]
        self.writer.db.execute(
            "UPDATE work_records SET worktree_queue_id = %s"
            " WHERE id = %s", (row_id, job_id))
        self.writer.db.commit()
        writes = self.writer.worktree_movement(PoolChange(
            action="assigned", repo=REPO, path="/trees/pool-1",
            worker="gr-seat-a", at=1000.0))
        self.assertEqual(writes, ["worktree.taken"])
        row = self._one(
            "SELECT state, job_id IS NOT NULL FROM worktree_queue")
        self.assertEqual(row, ("taken", True))
        writes = self.writer.worktree_movement(PoolChange(
            action="released", repo=REPO, path="/trees/pool-1", at=2000.0))
        self.assertEqual(writes, ["worktree.spent"])
        self.assertEqual(
            self._one("SELECT state FROM worktree_queue")[0], "spent")
