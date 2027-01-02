from __future__ import annotations
from domainschemakit import *  # noqa: F401,F403
from gameright.signal import domainschema  # noqa: E402


class DomainSchemaPostgres_part5:
    """The diff apply's specimens (GR #2210): the fast
    path that takes no domain lock, and the changed
    apply that runs only the statements whose objects
    do not stand — the two forms the adoption's
    timeout was cured by."""

    def _apply_past_holder(self, holder_sql):
        """Run an apply on its own connection while a
        holder transaction stands open on another:
        (report, waited). The holder is committed
        either way before the answer returns, so a
        waited apply is released, not left hanging."""
        import threading

        import psycopg

        holder = psycopg.connect(self.dsn)
        holder.execute(holder_sql)
        outcome: dict = {}

        def run() -> None:
            conn = psycopg.connect(self.dsn)
            try:
                outcome["report"] = domainschema.apply_schema(conn)
            except Exception as exc:  # surfaced by the assert
                outcome["error"] = exc
            finally:
                conn.close()

        thread = threading.Thread(target=run)
        thread.start()
        thread.join(timeout=30)
        waited = thread.is_alive()
        holder.commit()
        holder.close()
        thread.join(timeout=30)
        self.assertNotIn("error", outcome)
        return outcome.get("report"), waited

    def test_the_fast_path_takes_no_domain_lock(self):
        # The standing record names this build's form
        # (setUp's apply wrote it): a re-apply stands
        # down at the record, having asked for no lock
        # on any domain relation — a holder standing
        # open on the issue table, whose ALTERs the old
        # form re-stated on every adoption, does not
        # delay it at all.
        report, waited = self._apply_past_holder(
            "SELECT count(*) FROM issues")
        self.assertFalse(waited)
        self.assertTrue(report["standing"])
        self.assertEqual(report["executed"], 0)
        self.assertEqual(
            report["skipped"], len(domainschema.SCHEMA_STATEMENTS))

    def test_a_changed_apply_runs_only_what_does_not_stand(self):
        # Three objects struck and the record struck
        # with them (the unadopted amendment's shape):
        # the apply restores exactly the struck objects
        # and skips the standing set — and a holder on
        # an unrelated relation, whose locks the struck
        # statements never ask for, does not delay it.
        self.db.execute("DROP INDEX samples_at")
        self.db.execute(
            "ALTER TABLE workers"
            " DROP CONSTRAINT workers_direction_relay_fk")
        self.db.execute(
            "DROP TRIGGER domain_observed_finish_notify"
            " ON surface_observations")
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'an-older-form'"
            " WHERE id = 1")
        self.db.commit()
        report, waited = self._apply_past_holder(
            "SELECT count(*) FROM wake_entries")
        self.assertFalse(waited)
        self.assertFalse(report["standing"])
        self.assertLess(report["executed"], report["skipped"])
        self.assertIsNotNone(self.db.execute(
            "SELECT to_regclass('samples_at')").fetchone()[0])
        self.assertIsNotNone(self.db.execute(
            "SELECT 1 FROM pg_constraint WHERE conname ="
            " 'workers_direction_relay_fk'").fetchone())
        self.assertIsNotNone(self.db.execute(
            "SELECT 1 FROM pg_trigger WHERE tgname ="
            " 'domain_observed_finish_notify'"
            " AND NOT tgisinternal").fetchone())
        # The record names the whole standing again:
        # the next apply is the fast path's.
        again = domainschema.apply_schema(self.db)
        self.assertTrue(again["standing"])

    def test_an_apply_past_a_permanent_holder_fails_inside_its_bound(self):
        # The second diagnosis' specimen (GR #2210): a
        # holder that never releases — the standing
        # reader's form — meets an apply whose changed
        # statements need its relation. The old form
        # waited for the holder's life and stranded its
        # advisory lock past its own client's death;
        # the bounded form fails inside its lock-wait
        # bound, in the driver's plain words, and
        # strands nothing: the advisory lock stands
        # free behind it, and the released holder lets
        # the next apply through whole.
        import time

        import psycopg

        from gameright.signal.domainschema import apply as _apply

        self.db.execute(
            "DROP TRIGGER domain_observed_finish_notify"
            " ON surface_observations")
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'an-older-form'"
            " WHERE id = 1")
        self.db.commit()
        holder = psycopg.connect(self.dsn)
        # The holder's release stands registered
        # from the moment it opens: any assertion
        # failing between here and the release below
        # — the apply standing uncured is this
        # specimen's own red — must not leave the
        # holder's transaction standing, or the next
        # specimen's schema drop waits on it for the
        # process's life (the suite's two stalls on
        # this joint, GR #3146's course). Closing
        # without the commit rolls the transaction
        # back and frees its locks.
        self.addCleanup(holder.close)
        holder.execute("SELECT count(*) FROM surface_observations")
        bound = _apply._LOCK_WAIT_BOUND
        _apply._LOCK_WAIT_BOUND = "SET lock_timeout = '1500ms'"
        try:
            started = time.monotonic()
            with self.assertRaises(Exception) as caught:
                conn = psycopg.connect(self.dsn)
                try:
                    domainschema.apply_schema(conn)
                finally:
                    conn.close()
            waited = time.monotonic() - started
        finally:
            _apply._LOCK_WAIT_BOUND = bound
        self.assertLess(waited, 30)
        self.assertEqual(
            getattr(caught.exception, "sqlstate", None), "55P03")
        # Nothing stranded: the advisory lock the
        # failed apply queued for and held nothing of
        # stands free for the next hand.
        probe = psycopg.connect(self.dsn)
        try:
            taken = probe.execute(
                "SELECT pg_try_advisory_lock("
                "hashtext('gameright.domainschema.apply'))"
            ).fetchone()[0]
            self.assertTrue(taken)
        finally:
            probe.close()
        holder.commit()
        holder.close()
        report = domainschema.apply_schema(self.db)
        self.assertFalse(report["standing"])
        self.assertIsNotNone(self.db.execute(
            "SELECT 1 FROM pg_trigger WHERE tgname ="
            " 'domain_observed_finish_notify'"
            " AND NOT tgisinternal").fetchone())

    def test_an_object_lost_under_an_agreeing_record(self):
        # The census is the fast path's second leg: the
        # claim view struck while the record stands in
        # agreement — the incident a hand re-adoption is
        # the named cure for — meets the diff, not the
        # fast path, and the view stands again.
        self.db.execute("DROP VIEW issue_claim")
        self.db.commit()
        report = domainschema.apply_schema(self.db)
        self.assertFalse(report["standing"])
        self.assertIsNotNone(self.db.execute(
            "SELECT to_regclass('issue_claim')").fetchone()[0])
        again = domainschema.apply_schema(self.db)
        self.assertTrue(again["standing"])
    def test_an_apply_whose_queue_checks_stand_passes_a_standing_reader(self):
        # The adoption lock train's specimen (GR #2048,
        # 2026-12-28): a reader standing idle in
        # transaction on worktree_queue — the pool
        # fill's tail-read form — while an apply walks
        # its diff with the phase checks already
        # standing. The exception-guarded block this
        # cures took the table's exclusive lock before
        # its duplicate could fire, so the apply
        # starved behind the reader past its bound,
        # cycle after cycle, and the deployment's hash
        # never recorded; the presence-guarded block
        # reads the checks' standing in the catalog and
        # asks for no lock, so the apply completes
        # inside a short bound with the reader never
        # released.
        import psycopg

        from gameright.signal.domainschema import apply as _apply

        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'an-older-form'"
            " WHERE id = 1")
        self.db.commit()
        holder = psycopg.connect(self.dsn)
        holder.execute("SELECT count(*) FROM worktree_queue")
        bound = _apply._LOCK_WAIT_BOUND
        _apply._LOCK_WAIT_BOUND = "SET lock_timeout = '1500ms'"
        try:
            conn = psycopg.connect(self.dsn)
            try:
                report = domainschema.apply_schema(conn)
            finally:
                conn.close()
        finally:
            _apply._LOCK_WAIT_BOUND = bound
            holder.commit()
            holder.close()
        self.assertFalse(report["standing"])
        # The record names the whole standing again:
        # the next apply is the fast path's.
        again = domainschema.apply_schema(self.db)
        self.assertTrue(again["standing"])

    def test_the_phase_checks_land_where_they_lack(self):
        # The presence guard's other half: a database
        # whose phase checks do not stand gains all
        # three from the block, read back in the
        # catalog — the guard spares the lock where
        # the work stands, never the alter where it
        # lacks.
        for name in ("worktree_queue_ready_check",
                     "worktree_queue_in_use_check",
                     "worktree_queue_job_phase_check"):
            self.db.execute(
                "ALTER TABLE worktree_queue"
                f" DROP CONSTRAINT {name}")
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'an-older-form'"
            " WHERE id = 1")
        self.db.commit()
        report = domainschema.apply_schema(self.db)
        self.assertFalse(report["standing"])
        found = {row[0] for row in self.db.execute(
            "SELECT conname FROM pg_constraint"
            " WHERE conrelid = 'worktree_queue'::regclass"
            " AND conname LIKE 'worktree_queue_%_check'"
        ).fetchall()}
        self.assertTrue({
            "worktree_queue_ready_check",
            "worktree_queue_in_use_check",
            "worktree_queue_job_phase_check",
        } <= found)
