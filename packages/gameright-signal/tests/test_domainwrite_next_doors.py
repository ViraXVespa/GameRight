from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
from domainwritekit import REPO


class DomainWritePostgres_part9:
    # -- the worker's standing door (GR #2011) --------

    def _door_of(self, worker):
        return self._one(
            "SELECT door FROM workers WHERE name = %s", (worker,))[0]

    def _start_at_door(self, worker, door, at, number=None):
        refs = {"parent": ""}
        if number is not None:
            refs["issue_ref"] = f"{REPO}#{number}"
        return self.writer.worker_event(self._worker_event(
            "worker.started", at, worker=worker,
            sub_contact="GameRight", door=door, refs=refs, label="x"))

    def test_a_stated_door_rides_the_workers_row(self):
        # The door lands on the worker's own row even
        # where no Job opens: the statement is the
        # lifecycle's, not the Job's — the Job-only
        # carry was the fold where the axis died.
        writes = self._start_at_door(
            "gr-seat-a", "signal.ingress", 1000.0)
        self.assertEqual(writes, ["worker.opened"])
        self.assertEqual(self._count("work_records"), 0)
        self.assertEqual(
            self._door_of("gr-seat-a"), "signal.ingress")

    def test_a_stated_door_rides_beside_the_job(self):
        self._seed_issue()
        writes = self._start_at_door(
            "gr-seat-a", "signal.ingress", 1000.0, number=1765)
        self.assertEqual(
            writes, ["worker.opened", "work_record.opened"])
        self.assertEqual(
            self._door_of("gr-seat-a"), "signal.ingress")

    def test_a_duplicate_start_stating_nothing_keeps_the_door(self):
        self._start_at_door("gr-seat-a", "signal.ingress", 1000.0)
        self._start_at_door("gr-seat-a", "", 1100.0)
        self.assertEqual(
            self._door_of("gr-seat-a"), "signal.ingress")

    def test_a_later_statement_takes_the_door(self):
        self._start_at_door("gr-seat-a", "signal.ingress", 1000.0)
        self._start_at_door("gr-seat-a", "signal.page", 1100.0)
        self.assertEqual(self._door_of("gr-seat-a"), "signal.page")

    def test_the_finish_clears_the_door(self):
        self._seed_issue()
        self._start_at_door(
            "gr-seat-a", "signal.ingress", 1000.0, number=1765)
        self._finish()
        row = self._one(
            "SELECT standing, door FROM workers"
            " WHERE name = 'gr-seat-a'")
        self.assertEqual(row, ("finished", ""))

    def test_a_fresh_lifecycle_states_its_own(self):
        # A door on a closed lifecycle is history: the
        # next lifecycle's silence is its own, and its
        # own statement stands when it makes one.
        self._seed_issue()
        self._start_at_door(
            "gr-seat-a", "signal.ingress", 1000.0, number=1765)
        self._finish()
        self._start_at_door("gr-seat-a", "", 3000.0)
        self.assertEqual(self._door_of("gr-seat-a"), "")
        self._start_at_door("gr-seat-a", "signal.page", 3100.0)
        self.assertEqual(self._door_of("gr-seat-a"), "signal.page")

    def test_the_launcher_exit_clears_the_door(self):
        self._start_at_door("gr-seat-a", "signal.ingress", 1000.0)
        self.writer.worker_exit("gr-seat-a", died=False, at=2000.0)
        row = self._one(
            "SELECT standing, door FROM workers"
            " WHERE name = 'gr-seat-a'")
        self.assertEqual(row, ("finished", ""))
        self._start_at_door("gr-seat-a", "signal.ingress", 3000.0)
        self.writer.worker_exit(
            "gr-seat-a", died=True, exit_state="exit code 3",
            at=4000.0)
        row = self._one(
            "SELECT standing, door FROM workers"
            " WHERE name = 'gr-seat-a'")
        self.assertEqual(row, ("died", ""))
