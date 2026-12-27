from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
from domainwritekit import REPO


class DomainWritePostgres_part4:
    def test_finish_declaim_rides_the_claims_channel(self):
        import psycopg

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_claims")
            self._seed_issue()
            self._claim_for("gr-seat-a", 1765)
            self._finish()
            got = [notice.payload for notice in listener.notifies(timeout=5)]
            released = [p for p in got if '"action":"released"' in p]
            self.assertEqual(len(released), 1)
            self.assertIn('"worker":"gr-seat-a"', released[0])
            self.assertIn('"number":1765', released[0])
            self.assertIn(f'"repo":"{REPO}"', released[0])
        finally:
            listener.close()

    def test_finish_holding_no_claim_writes_nothing_extra(self):
        import psycopg

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_claims")
            listener.execute("LISTEN gameright_domain")
            self._seed_issue()
            self.writer.worker_event(self._worker_event(
                "worker.started", 1000.0, worker="gr-seat-a",
                sub_contact="GameRight", door="signal.ingress",
                refs={"issue_ref": f"{REPO}#1765", "parent": ""},
                label="x"))
            list(listener.notifies(timeout=1))  # the seed's
            # and the start's notices stand collected; the
            # finish's own are what the assertions read
            writes = self._finish()
            self.assertEqual(writes, ["worker.finished", "work_record.closed"])
            got = [(n.channel, n.payload)
                   for n in listener.notifies(timeout=1)]
            self.assertEqual([g for g in got if g[0] == "gameright_claims"],
                             [])
            self.assertEqual(
                [g for g in got if '"table":"issues"' in g[1]], [])
            # No issue row moved, so the twin stands empty.
            self.assertEqual(self._count("issues_history"), 0)
        finally:
            listener.close()

    def test_worker_start_naming_untracked_issue_opens_no_job(self):
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#9999", "parent": ""}, label="x")
        writes = self.writer.worker_event(started)
        self.assertEqual(writes, ["worker.opened"])
        self.assertEqual(self._count("work_records"), 0)

    def test_worker_start_short_ref_opens_the_job(self):
        # The emissions' own form: the wrapper's help and
        # every desk's records carry the short ref
        # ("GameRight#1765"), whose head is a bare repo
        # name. It resolves to the standing repository row
        # of that name, and the Job opens on the tracked
        # issue (GR #2143).
        self._seed_issue()
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": "GameRight#1765", "parent": ""},
            label="x")
        writes = self.writer.worker_event(started)
        self.assertEqual(
            writes, ["worker.opened", "work_record.opened"])
        job = self._one(
            "SELECT i.number FROM work_records w"
            " JOIN issues i ON i.id = w.issue_id")
        self.assertEqual(job, (1765,))
        # And no (name, '') repository row is minted by
        # the resolution.
        self.assertEqual(
            self._one("SELECT COUNT(*) FROM repositories"
                      " WHERE name = ''"), (0,))

    def test_worker_start_unknown_repo_name_opens_no_job(self):
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": "NoSuchRepo#1765", "parent": ""},
            label="x")
        writes = self.writer.worker_event(started)
        self.assertEqual(writes, ["worker.opened"])
        self.assertEqual(self._count("work_records"), 0)
        self.assertEqual(self._count("repositories"), 0)

    def test_worker_exit_clean_writes_finished(self):
        self._start_and_claim()
        writes = self.writer.worker_exit("gr-seat-a", died=False, at=3000.0)
        self.assertEqual(
            writes, ["worker.finished", "work_record.closed",
                     "claim.released"])
        self.assertEqual(
            self._one("SELECT standing, exit_state FROM workers"
                      " WHERE name = 'gr-seat-a'"),
            ("finished", None))
        job = self._one(
            "SELECT outcome, finished_at IS NOT NULL FROM work_records")
        self.assertEqual(job, ("finished", True))
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE number = 1765"),
            (None,))

    def test_worker_exit_death_writes_died_with_exit_state(self):
        self._start_and_claim()
        writes = self.writer.worker_exit(
            "gr-seat-a", died=True, exit_state="exit code 3", at=3000.0)
        self.assertEqual(
            writes, ["worker.died_unexpectedly", "work_record.closed",
                     "wake.worker-stopped", "claim.released"])
        self.assertEqual(
            self._one("SELECT standing, exit_state FROM workers"
                      " WHERE name = 'gr-seat-a'"),
            ("died", "exit code 3"))
        # The Job closes under the death's own outcome,
        # the exit state standing as its proof.
        job = self._one(
            "SELECT outcome, proof, finished_at IS NOT NULL"
            " FROM work_records")
        self.assertEqual(job, ("died", "exit code 3", True))
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE number = 1765"),
            (None,))
        # The twin carries the death's closing of the
        # life before it: the worker's open version
        # stands in the history, its period closed by
        # the death write.
        twin = self._one(
            "SELECT count(*) FROM workers_history"
            " WHERE name = 'gr-seat-a' AND standing = 'open'"
            " AND upper(sys_period) IS NOT NULL")
        self.assertGreaterEqual(twin[0], 1)

    def test_worker_exit_death_without_exit_state_is_refused(self):
        self._start_and_claim()
        with self.assertRaises(ValueError):
            self.writer.worker_exit("gr-seat-a", died=True, at=3000.0)
        self.assertEqual(
            self._one("SELECT standing FROM workers"
                      " WHERE name = 'gr-seat-a'"),
            ("open",))

    def test_flat_form_start_joins_desk_from_sub_contact(self):
        root = self._desk_root()
        self._seed_issue()
        # The flat emission form: no parent field stands in
        # its refs — the desk rides the envelope alone.
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-flat",
            sub_contact="GameRight", door="signal.write",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""},
            label="the flat form")
        writes = self.writer.worker_event(started)
        self.assertEqual(writes, ["worker.opened", "work_record.opened"])
        row = self._one(
            "SELECT parent_id, level FROM workers"
            " WHERE name = 'gr-seat-flat'")
        self.assertEqual(row, (root, 1))
        # And the seating act seats it whole: the desk's
        # assignments entry and a dispatch-born tree
        # stand, and
        # assign_next takes the claim, the tree, and opens
        # the Job — the staged form of GR #1769's proof,
        # run for the flat form.
        from gameright.signal import domainassign
        seat = self._one(
            "SELECT id FROM workers WHERE name = 'gr-seat-flat'")[0]
        repo_id = self._one(
            "SELECT id FROM repositories WHERE name = 'GameRight'")[0]
        issue_id = self._one(
            "SELECT id FROM issues WHERE number = 1765")[0]
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id)"
            " VALUES (%s, 'GameRight', %s)", (root, repo_id))
        tree = self.db.execute(
            "INSERT INTO worktree_queue"
            " (name, path, repository_id, preparation, state, taken_at)"
            " VALUES ('wt-flat', '/tmp/wt-flat', %s, 'clean tree', 'taken',"
            " clock_timestamp())"
            " RETURNING id", (repo_id,)).fetchone()[0]
        self.db.commit()
        got = domainassign.assign_next(self.db, seat, door="signal.write")
        self.assertIsNotNone(got)
        self.assertEqual(got.issue_id, issue_id)
        self.assertEqual(got.worktree_queue_id, tree)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (issue_id,))[0],
            seat)

    # -- the finish writes its record whole (GR #2135) --

    def _stand_row_without_a_job(self, worker="gr-seat-a"):
        """A worker row standing with no Job open: the
        start names no issue, so the opening act opens
        nothing — the row stands, current_item empty."""
        return self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker=worker,
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": "", "parent": ""}, label=""))

    def test_finish_without_an_open_job_writes_the_record_whole(self):
        self._stand_row_without_a_job()
        self.assertEqual(self._count("work_records"), 0)
        self._seed_issue()
        writes = self._finish()
        self.assertEqual(writes, ["worker.finished", "work_record.written"])
        job = self._one(
            "SELECT desk, door, outcome, proof,"
            " started_at IS NOT NULL, finished_at FROM work_records")
        from datetime import datetime, timezone
        self.assertEqual(
            job, ("GameRight", "signal.ingress", "finished",
                  "PR #1825", True,
                  datetime.fromtimestamp(2000.0, timezone.utc)))

    def test_finish_writes_from_the_workers_standing_item(self):
        # The start names the issue before the domain
        # tracks it: no Job opens, and the row carries
        # the ref as its standing item. The finish names
        # no issue of its own — the record resolves from
        # the standing item.
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""},
            label="x"))
        self.assertEqual(self._count("work_records"), 0)
        self._seed_issue()
        writes = self.writer.worker_event(self._worker_event(
            "worker.finished", 2000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"proof_ref": "PR #1825"}))
        self.assertEqual(writes, ["worker.finished", "work_record.written"])
        self.assertEqual(
            self._one("SELECT outcome, proof FROM work_records"),
            ("finished", "PR #1825"))

    def test_finish_naming_no_resolvable_item_writes_no_record(self):
        self._stand_row_without_a_job()
        writes = self.writer.worker_event(self._worker_event(
            "worker.finished", 2000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={}))
        self.assertEqual(writes, ["worker.finished"])
        self.assertEqual(self._count("work_records"), 0)

    def test_finish_for_a_never_started_worker_writes_no_record(self):
        # The finish mints the row it closes (the
        # noticing's specimen): no record stands for a
        # row the finish itself created.
        self._seed_issue()
        writes = self._finish(worker="gr-seat-ghost")
        self.assertEqual(writes, ["worker.finished"])
        self.assertEqual(self._count("work_records"), 0)
        self.assertEqual(
            self._one("SELECT standing FROM workers"
                      " WHERE name = 'gr-seat-ghost'"),
            ("finished",))

    def test_a_redelivered_finish_writes_no_second_record(self):
        self._stand_row_without_a_job()
        self._seed_issue()
        self._finish()
        writes = self._finish()
        self.assertEqual(writes, ["worker.finished"])
        self.assertEqual(self._count("work_records"), 1)

    def test_a_reported_death_without_an_open_job_writes_its_record(self):
        self._stand_row_without_a_job()
        self._seed_issue()
        writes = self.writer.worker_event(self._worker_event(
            "worker.died", 2000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765"}))
        self.assertEqual(
            writes, ["worker.finished", "work_record.written",
                     "wake.worker-stopped"])
        self.assertEqual(
            self._one("SELECT outcome FROM work_records"), ("died",))

    def test_worker_exit_without_an_open_job_writes_the_record_whole(self):
        # The launcher's clean exit, the row standing
        # with its item in ref form and no Job open:
        # the record stands, its desk and door the
        # schema's empty form — the launcher states
        # neither, and the write fills neither.
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""},
            label="x"))
        self.assertEqual(self._count("work_records"), 0)
        self._seed_issue()
        writes = self.writer.worker_exit("gr-seat-a", died=False, at=3000.0)
        self.assertEqual(writes, ["worker.finished", "work_record.written"])
        self.assertEqual(
            self._one("SELECT desk, door, outcome FROM work_records"),
            ("", "", "finished"))

    def test_worker_exit_for_a_never_standing_worker_writes_no_record(self):
        writes = self.writer.worker_exit("gr-seat-ghost", died=False,
                                         at=3000.0)
        self.assertEqual(writes, ["worker.finished"])
        self.assertEqual(self._count("work_records"), 0)

    def test_explicit_parent_governs_over_the_derivation(self):
        root = self._desk_root()
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": "", "parent": "GameRight desk"},
            label="the nested form")
        self.writer.worker_event(started)
        parent = self._one(
            "SELECT p.name FROM workers w JOIN workers p"
            " ON p.id = w.parent_id WHERE w.name = 'gr-seat-a'")
        self.assertEqual(parent[0], "GameRight desk")
        self.assertNotEqual(
            self._one("SELECT parent_id FROM workers"
                      " WHERE name = 'gr-seat-a'")[0], root)
