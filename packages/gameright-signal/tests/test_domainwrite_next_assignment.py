from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
from domainwritekit import REPO


class DomainWritePostgres_part11:
    # -- the worker's declared assignment (GR #3026) --

    def _assignment_of(self, worker):
        return self._one(
            "SELECT assignment_steps, assignment_routing"
            " FROM workers WHERE name = %s", (worker,))

    def _start_assigned(self, worker, steps, routing, at,
                        number=None):
        refs = {"parent": ""}
        if number is not None:
            refs["issue_ref"] = f"{REPO}#{number}"
        return self.writer.worker_event(self._worker_event(
            "worker.started", at, worker=worker,
            sub_contact="GameRight", assignment_steps=steps,
            assignment_routing=routing, refs=refs, label="x"))

    def test_a_stated_assignment_rides_the_workers_row(self):
        # The desk's acceptance, first form: a worker
        # seated under a named routing stands with its
        # routing name and its canonical step-set on
        # the row.
        writes = self._start_assigned(
            "gr-seat-a", "UPI", "gather-uip-document", 1000.0)
        self.assertEqual(writes, ["worker.opened"])
        self.assertEqual(
            self._assignment_of("gr-seat-a"),
            ("UPI", "gather-uip-document"))

    def test_an_explicit_set_stands_with_no_name(self):
        # The acceptance's second form: a worker seated
        # under an explicit set stands with the set and
        # no routing name.
        self._start_assigned("gr-seat-a", "G", "", 1000.0)
        self.assertEqual(
            self._assignment_of("gr-seat-a"), ("G", None))

    def test_a_duplicate_start_stating_nothing_keeps_the_assignment(self):
        self._start_assigned(
            "gr-seat-a", "UPI", "gather-uip-document", 1000.0)
        self._start_assigned("gr-seat-a", "", "", 1100.0)
        self.assertEqual(
            self._assignment_of("gr-seat-a"),
            ("UPI", "gather-uip-document"))

    def test_a_restated_assignment_restates_both_fields(self):
        # A set assigned without a routing clears a
        # standing name: the pair is restated whole, so
        # no stale provenance rides a new assignment.
        self._start_assigned(
            "gr-seat-a", "UPI", "gather-uip-document", 1000.0)
        self._start_assigned("gr-seat-a", "DUPIG", "", 1100.0)
        self.assertEqual(
            self._assignment_of("gr-seat-a"), ("DUPIG", None))

    def test_the_finish_clears_the_assignment(self):
        self._seed_issue()
        self._start_assigned(
            "gr-seat-a", "UPI", "gather-uip-document",
            1000.0, number=1765)
        self._finish()
        row = self._one(
            "SELECT standing, assignment_steps,"
            " assignment_routing FROM workers"
            " WHERE name = 'gr-seat-a'")
        self.assertEqual(row, ("finished", None, None))

    def test_a_fresh_lifecycle_states_its_own(self):
        self._seed_issue()
        self._start_assigned(
            "gr-seat-a", "UPI", "gather-uip-document",
            1000.0, number=1765)
        self._finish()
        self._start_assigned("gr-seat-a", "", "", 3000.0)
        self.assertEqual(
            self._assignment_of("gr-seat-a"), (None, None))
        self._start_assigned("gr-seat-a", "A", "", 3100.0)
        self.assertEqual(
            self._assignment_of("gr-seat-a"), ("A", None))

    def test_the_launcher_exit_clears_the_assignment(self):
        self._start_assigned("gr-seat-a", "UPI", "", 1000.0)
        self.writer.worker_exit("gr-seat-a", died=False, at=2000.0)
        self.assertEqual(
            self._assignment_of("gr-seat-a"), (None, None))
        self._start_assigned("gr-seat-a", "UPI", "", 3000.0)
        self.writer.worker_exit(
            "gr-seat-a", died=True, exit_state="exit code 3",
            at=4000.0)
        self.assertEqual(
            self._assignment_of("gr-seat-a"), (None, None))

    def test_a_malformed_step_set_is_refused_by_the_schema(self):
        # The column's own check is the schema's
        # guarantee, standing behind the envelope's
        # grammar (which refuses the same string at
        # the event's construction): a set outside the
        # canonical sets does not land, whatever wrote
        # it — here a write that bypasses the envelope
        # entirely.
        import psycopg

        with self.assertRaises(psycopg.errors.CheckViolation):
            self.db.execute(
                "INSERT INTO workers (name, assignment_steps)"
                " VALUES ('gr-seat-a', 'PIU')")
        self.db.rollback()
        row = self._one(
            "SELECT count(*) FROM workers"
            " WHERE name = 'gr-seat-a'")
        self.assertEqual(row[0], 0)

    def test_the_schema_admits_the_ten_letters_and_refuses_the_seven(self):
        # The restated check (GR #3057), at the schema's
        # own face: the full ten-letter set lands on a
        # direct write, and the old canonical spelling
        # of a standing set — another order under the
        # ten letters — is refused by the check itself.
        import psycopg

        self.db.execute(
            "INSERT INTO workers (name, assignment_steps)"
            " VALUES ('gr-seat-a', 'DUCTAPERIG')")
        row = self._one(
            "SELECT assignment_steps FROM workers"
            " WHERE name = 'gr-seat-a'")
        self.assertEqual(row[0], "DUCTAPERIG")
        self.db.rollback()
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.db.execute(
                "INSERT INTO workers (name, assignment_steps)"
                " VALUES ('gr-seat-a', 'GUIPD')")
        self.db.rollback()
