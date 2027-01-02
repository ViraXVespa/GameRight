from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
import os
import threading
import time
import unittest
from unittest import mock
from gameright.signal import (  # noqa: E402
    domainconsume,
    domainread,
    domainschema,
    domainwake,
    domainwrite,
)
from gameright.signal.domainread import refresh as _refresh
from gameright.signal.domainschema import apply as _apply
from gameright.signal.domainschema import contention


DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DomainAdoptionPostgresTests(unittest.TestCase):
    """GR #2867's specimens, against one scratch
    database: the adoption contention record (shape
    (c)) and the consumers' per-item transaction grain
    (the transaction cure).

    The contention specimens stand a holder the way
    the card's specimens stood — a peer consumer's
    session holding a changed view's share lock, and
    a session holding the schema apply's own advisory
    lock — and read what the refused apply itself
    lands: the holder named in the failure's words
    and in ``adoption_contentions``, in the refusal's
    own act. The cured-side specimen stands the same
    changed view against a holder whose transaction
    is one item long: the adoption waits inside its
    bound and lands whole, and no contention row
    stands.

    The grain specimens plant a pass of three items
    per consumer, fail the second item's act, and
    read the standing state on a fresh connection:
    the first item's writes stand committed, the
    second's stand rolled back, the third's were
    never attempted — the item is the transaction,
    where the pass-long form would have held all
    three in one span and lost the first's work to
    the second's failure."""

    _scratch = "gr_adoption_test_2867"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        self.addCleanup(self.db.close)

    # -- plumbing ------------------------------------

    def _conn(self, application_name=None):
        import psycopg

        conn = psycopg.connect(
            self.dsn, application_name=application_name or "")
        self.addCleanup(conn.close)
        return conn

    def _consumer(self, cls):
        return cls(self._conn(), self._conn())

    def _fresh(self, sql, params=()):
        conn = self._conn()
        row = conn.execute(sql, params).fetchone()
        conn.commit()
        return row

    def _desk_world(self):
        """The consume kit's standing world: a desk,
        its seat, its assignment, and its issues."""
        db = self.db
        desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        seat = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-seat-a', 'seat', %s) RETURNING id",
            (desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap)"
            " VALUES (%s, 'GameRight', %s, 'signal.system', 2)",
            (desk, self.repo),
        )
        db.commit()
        return desk, seat

    def _issue(self, number, *, state="open", claimed_by=None):
        row = self.db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " state, claimed_by, claimed_at)"
            " VALUES (%s, %s, %s, %s, %s,"
            " CASE WHEN %s::bigint IS NULL THEN NULL"
            " ELSE now() END) RETURNING id",
            (self.repo, number, f"issue {number}", state,
             claimed_by, claimed_by),
        ).fetchone()[0]
        self.db.commit()
        return row

    # -- the contention record: the read layer --------

    def _changed_relations_view(self):
        """The standing_relations view re-stated in
        the database in an older form — the same
        columns under a wrapped query, so the build's
        deparsed definition differs and the apply
        must replace the view — with the layer's
        record falsified, so the apply walks its acts
        instead of standing down on the fast path."""
        statement = next(
            s for s in domainread.READ_STATEMENTS
            if s.startswith(
                "CREATE OR REPLACE VIEW standing_relations"))
        query = statement.split(
            "CREATE OR REPLACE VIEW standing_relations AS", 1)[1]
        self.db.execute(
            "CREATE OR REPLACE VIEW standing_relations AS"
            f" SELECT * FROM ({query}) AS _older")
        self.db.execute(
            "UPDATE read_layer_standings"
            " SET statements_hash = 'an-older-form' WHERE id = 1")
        self.db.commit()

    def test_a_read_layer_refusal_names_its_holder(self):
        self._changed_relations_view()
        holder = self._conn("consumer-disposal")
        holder.execute("SELECT * FROM standing_relations")
        holder_pid = holder.execute(
            "SELECT pg_backend_pid()").fetchone()[0]
        bound = _refresh._LOCK_WAIT_BOUND
        _refresh._LOCK_WAIT_BOUND = "SET lock_timeout = '1500ms'"
        try:
            with self.assertRaises(
                    contention.AdoptionContention) as caught:
                domainread.apply_read_layer(self._conn())
        finally:
            _refresh._LOCK_WAIT_BOUND = bound
        words = str(caught.exception)
        self.assertIn("consumer-disposal", words)
        self.assertIn("standing_relations", words)
        row = self._fresh(
            "SELECT leg, act, holder_application, holder_pid,"
            " holder_state FROM adoption_contentions")
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "read layer")
        self.assertIn("standing_relations", row[1])
        self.assertEqual(row[2], "consumer-disposal")
        self.assertEqual(row[3], holder_pid)
        self.assertEqual(row[4], "idle in transaction")
        # The holder released, the adoption lands
        # whole: the refusal was the bound's, not the
        # layer's.
        holder.commit()
        report = domainread.apply_read_layer(self._conn())
        self.assertFalse(report["standing"])
        again = domainread.apply_read_layer(self._conn())
        self.assertTrue(again["standing"])

    def test_an_item_long_holder_lets_the_adoption_land(self):
        self._changed_relations_view()
        holder = self._conn("consumer-disposal")
        holder.execute("SELECT * FROM standing_relations")
        release = threading.Timer(0.6, holder.commit)
        bound = _refresh._LOCK_WAIT_BOUND
        _refresh._LOCK_WAIT_BOUND = "SET lock_timeout = '10s'"
        try:
            release.start()
            report = domainread.apply_read_layer(self._conn())
        finally:
            release.join()
            _refresh._LOCK_WAIT_BOUND = bound
        self.assertFalse(report["standing"])
        # No refusal stood, so no record stands: the
        # table the write itself stands was never
        # written to.
        row = self._fresh(
            "SELECT to_regclass('adoption_contentions')")
        if row[0] is not None:
            count = self._fresh(
                "SELECT count(*) FROM adoption_contentions")
            self.assertEqual(count[0], 0)
        again = domainread.apply_read_layer(self._conn())
        self.assertTrue(again["standing"])

    # -- the contention record: the schema ------------

    def test_a_schema_refusal_names_its_advisory_holder(self):
        holder = self._conn("consumer-refill")
        holder.execute(
            "SELECT pg_advisory_lock("
            "hashtext('gameright.domainschema.apply'))")
        holder.commit()
        holder_pid = holder.execute(
            "SELECT pg_backend_pid()").fetchone()[0]
        bound = _apply._LOCK_WAIT_BOUND
        _apply._LOCK_WAIT_BOUND = "SET lock_timeout = '1500ms'"
        try:
            with self.assertRaises(
                    contention.AdoptionContention) as caught:
                domainschema.apply_schema(self._conn())
        finally:
            _apply._LOCK_WAIT_BOUND = bound
        words = str(caught.exception)
        self.assertIn("consumer-refill", words)
        self.assertIn("advisory lock", words)
        row = self._fresh(
            "SELECT leg, act, holder_application, holder_pid"
            " FROM adoption_contentions")
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "schema")
        self.assertIn("advisory lock", row[1])
        self.assertEqual(row[2], "consumer-refill")
        self.assertEqual(row[3], holder_pid)
        holder.execute(
            "SELECT pg_advisory_unlock("
            "hashtext('gameright.domainschema.apply'))")
        holder.commit()
        report = domainschema.apply_schema(self._conn())
        self.assertTrue(report["standing"])

    def test_a_failed_schema_apply_releases_its_lock_in_its_act(self):
        # GR #3092: an apply forced to fail
        # mid-composition releases the schema advisory
        # lock in its own act, whatever the failing
        # statement left standing — the failed session,
        # its connection still open, holds no granted
        # lock after the failure, and a second apply in
        # the same process completes without waiting on
        # the first's lock. In the form this cures, the
        # release's unlock was attempted on the failed
        # statement's aborted transaction, refused by
        # the server and swallowed, and the lock rode
        # the connection's close — which a holder of
        # the connection can postpone past every
        # following apply (GR #3059's cascade).
        import psycopg

        failed = self._conn("failed-apply")
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'an-older-form'"
            " WHERE id = 1")
        self.db.commit()
        plan = [
            (None, ("CREATE TABLE gr3092_group_one"
                    " (id int)",)),
            (None, ("SELECT no_such_function_3092()",)),
            (None, ("CREATE TABLE gr3092_group_three"
                    " (id int)",)),
        ]
        saved = _apply._PLAN
        _apply._PLAN = plan
        try:
            with self.assertRaises(
                    psycopg.errors.UndefinedFunction):
                domainschema.apply_schema(failed)
        finally:
            _apply._PLAN = saved
        # The failure stood mid-composition: the first
        # group stands committed, the third never ran.
        self.assertIsNotNone(self._fresh(
            "SELECT to_regclass('gr3092_group_one')")[0])
        self.assertIsNone(self._fresh(
            "SELECT to_regclass('gr3092_group_three')")[0])
        # The failed session stands open — and holds
        # no granted advisory lock: the release stood
        # in the failed act itself, not in the
        # connection's close.
        row = self._fresh(
            "SELECT count(*) FROM pg_locks"
            " WHERE locktype = 'advisory' AND granted"
            " AND classid = 0 AND objid ="
            " hashtext('gameright.domainschema.apply')::oid")
        self.assertEqual(row[0], 0)
        # A second apply in the same process completes
        # without waiting on the first's lock: it lands
        # well inside the standing bound the refused
        # form would have spent whole before refusing.
        start = time.monotonic()
        report = domainschema.apply_schema(self._conn())
        elapsed = time.monotonic() - start
        self.assertLess(elapsed, 30)
        self.assertFalse(report["standing"])
        again = domainschema.apply_schema(self._conn())
        self.assertTrue(again["standing"])

    def test_the_refusal_reads_only_the_lock_bound(self):
        # A statement cancelled for another ground is
        # not a contention: the state alone does not
        # name it, the words must.
        class _Failure(Exception):
            sqlstate = "55P03"

        self.assertTrue(contention.is_lock_timeout(_Failure(
            "canceling statement due to lock timeout")))
        self.assertFalse(contention.is_lock_timeout(_Failure(
            "could not obtain lock on relation")))
        other = _Failure("canceling statement due to"
                         " lock timeout")
        other.sqlstate = "57014"
        self.assertFalse(contention.is_lock_timeout(other))

    def test_statement_relation_reads_the_named_object(self):
        parse = contention.statement_relation
        self.assertEqual(
            parse("CREATE TABLE IF NOT EXISTS workers ("),
            "workers")
        self.assertEqual(
            parse("CREATE OR REPLACE VIEW standing_workers"
                  " AS SELECT 1"), "standing_workers")
        self.assertEqual(
            parse("CREATE UNIQUE INDEX ix ON deliveries"
                  " (desk)"), "deliveries")
        self.assertEqual(
            parse("ALTER TABLE workers ADD COLUMN x int"),
            "workers")
        self.assertEqual(
            parse("INSERT INTO schema_standings VALUES"
                  " (1)"), "schema_standings")
        self.assertIsNone(
            parse("CREATE OR REPLACE FUNCTION f() RETURNS"
                  " void AS $$ $$ LANGUAGE plpgsql"))

    # -- the grain: disposal ----------------------------

    def test_disposal_commits_per_wake_row(self):
        consumer = self._consumer(
            domainconsume.WakeDisposalConsumer)
        wakes = []
        for number in (109, 110, 111):
            pr = self.db.execute(
                "INSERT INTO pull_requests (repository_id,"
                " number, title, state) VALUES (%s, %s, %s,"
                " 'merged') RETURNING id",
                (self.repo, number, f"PR {number}"),
            ).fetchone()[0]
            self.db.commit()
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_OUTSIDE_PR,
                "pr opened", pull_request_id=pr,
                refs={"surface": "github"})
            self.db.commit()
            wakes.append(wake_id)
        original = domainwake.dispose_wake_in

        def flaky(db, wake_id, *args, **kwargs):
            if int(wake_id) == wakes[1]:
                raise RuntimeError("the second row's act fails")
            return original(db, wake_id, *args, **kwargs)

        with mock.patch.object(
                domainwake, "dispose_wake_in", flaky):
            with self.assertRaises(RuntimeError):
                consumer._act([], [])
        first = self._fresh(
            "SELECT disposition FROM wake_entries WHERE id = %s",
            (wakes[0],))
        self.assertEqual(first[0], "no-act")
        for wake_id in wakes[1:]:
            row = self._fresh(
                "SELECT disposition FROM wake_entries"
                " WHERE id = %s", (wake_id,))
            self.assertIsNone(row[0])

    # -- the grain: board -------------------------------

    def test_board_commits_per_notice(self):
        desk, seat = self._desk_world()
        consumer = self._consumer(domainconsume.BoardRouter)
        notices = []
        for index, number in enumerate((1768, 1700, 1701)):
            issue = self._issue(number, claimed_by=seat)
            notices.append(domainconsume.Notice(
                domainconsume.CLAIMS, {
                    "repo": "ViraXVespa/GameRight",
                    "number": number, "worker": "gr-seat-a",
                    "action": "taken",
                    "at": 1766000000.0 + index}))
        original = consumer._deliver
        calls = []

        def flaky(result, *args, **kwargs):
            calls.append(1)
            if len(calls) == 2:
                raise RuntimeError("the second notice fails")
            return original(result, *args, **kwargs)

        consumer._deliver = flaky
        with self.assertRaises(RuntimeError):
            consumer._act(notices, [])
        rows = self._fresh("SELECT count(*) FROM deliveries")
        self.assertEqual(rows[0], 1)
        row = self._fresh(
            "SELECT refs->>'issue_ref' FROM deliveries")
        self.assertEqual(row[0], "GameRight#1768")

    # -- the grain: wiring ------------------------------

    def test_wiring_commits_per_trigger(self):
        self._desk_world()
        self._issue(1768, state="closed")
        self._issue(1700)
        consumer = self._consumer(domainconsume.WiringConsumer)
        import json

        for number in (1768, 1700):
            config = json.dumps({
                "watch": {
                    "panel": "issues",
                    "repo": "ViraXVespa/GameRight",
                    "number": number, "field": "state",
                    "equals": "closed"},
                "deliver": {
                    "desk": "GameRight", "kind": "wiring.fired",
                    "summary": f"GameRight#{number} closed"}})
            self.db.execute(
                "INSERT INTO triggers (name, config)"
                " VALUES (%s, %s)",
                (f"issue-{number}-closed", config))
        self.db.commit()
        original = consumer._watched_row

        def flaky(watch):
            if int(watch.get("number") or 0) == 1700:
                raise RuntimeError("the second trigger fails")
            return original(watch)

        consumer._watched_row = flaky
        with self.assertRaises(RuntimeError):
            consumer._act([], [])
        rows = self._fresh("SELECT count(*) FROM deliveries")
        self.assertEqual(rows[0], 1)
        fired = self._fresh(
            "SELECT config->'fired' IS NOT NULL FROM triggers"
            " WHERE name = 'issue-1768-closed'")
        self.assertTrue(fired[0])
        unfired = self._fresh(
            "SELECT config->'fired' IS NOT NULL FROM triggers"
            " WHERE name = 'issue-1700-closed'")
        self.assertFalse(unfired[0])

    # -- the grain: sweep -------------------------------

    def test_sweep_commits_per_pool(self):
        from gameright.signal.domainwrite import (
            verification_crank, verification_sweeps)

        consumer = self._consumer(domainconsume.SweepConsumer)

        def crank(db, pool, *, by=None):
            if pool == "pool-b":
                raise RuntimeError("the second pool fails")
            db.execute(
                "INSERT INTO deliveries (desk, kind, summary,"
                " refs) VALUES ('GameRight', 'sweep.cranked',"
                " %s, '{}')", (pool,))
            return (0, pool, 0, 0, 0, 1, 0)

        with mock.patch.object(
                verification_sweeps, "due_pools",
                lambda db: ["pool-a", "pool-b"]), \
                mock.patch.object(
                    verification_crank, "crank_pool", crank):
            with self.assertRaises(RuntimeError):
                consumer._act([], [])
        rows = self._fresh("SELECT count(*) FROM deliveries")
        self.assertEqual(rows[0], 1)
        row = self._fresh("SELECT summary FROM deliveries")
        self.assertEqual(row[0], "pool-a")

    # -- the grain: reconcile ---------------------------

    def test_reconcile_commits_per_leg(self):
        desk, seat = self._desk_world()
        issue = self._issue(1768, claimed_by=seat)
        db = self.db
        job = db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk) VALUES (%s, %s, 'GameRight') RETURNING id",
            (seat, issue)).fetchone()[0]
        done_job = db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk, finished_at, outcome) VALUES (%s, %s,"
            " 'GameRight', clock_timestamp(), 'finished')"
            " RETURNING id", (desk, issue)).fetchone()[0]
        db.execute(
            "INSERT INTO worktree_queue (name, path,"
            " repository_id, state, job_id, taken_at)"
            " VALUES ('pool-1', '/tmp/p1', %s, 'taken', %s,"
            " clock_timestamp())", (self.repo, done_job))
        db.execute(
            "UPDATE workers SET standing = 'finished'"
            " WHERE id = %s", (seat,))
        db.commit()
        consumer = self._consumer(
            domainconsume.DomainReconciler)

        def flaky(result):
            raise RuntimeError("the third leg fails")

        consumer._orphaned_jobs = flaky
        with self.assertRaises(RuntimeError):
            consumer._act([], [])
        # The stale-claim leg (the second) stands
        # committed; the legs past the failure never
        # ran.
        claimed = self._fresh(
            "SELECT claimed_by FROM issues WHERE id = %s",
            (issue,))
        self.assertIsNone(claimed[0])
        kinds = self._fresh(
            "SELECT count(*) FROM reconciler_corrections"
            " WHERE kind = 'stale-claim'")
        self.assertEqual(kinds[0], 1)
        tree = self._fresh(
            "SELECT state FROM worktree_queue"
            " WHERE name = 'pool-1'")
        self.assertEqual(tree[0], "taken")
        outcome = self._fresh(
            "SELECT outcome FROM work_records WHERE id = %s",
            (job,))
        self.assertIsNone(outcome[0])

    # -- the grain: refill ------------------------------

    def test_refill_commits_per_finish(self):
        db = self.db
        desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap)"
            " VALUES (%s, 'GameRight', %s, 'signal.system', 2)",
            (desk, self.repo),
        )
        db.commit()
        consumer = self._consumer(domainconsume.RefillConsumer)
        finished = []
        for name in ("gr-fin-a", "gr-fin-b", "gr-fin-c"):
            row = self.db.execute(
                "INSERT INTO workers (name, kind, parent_id,"
                " standing) VALUES (%s, 'seat', %s, 'finished')"
                " RETURNING id", (name, desk)).fetchone()[0]
            finished.append(row)
        self.db.commit()
        original = consumer._draw
        calls = []

        def flaky(result, freed, source_key):
            calls.append(1)
            if len(calls) == 2:
                raise RuntimeError("the second finish fails")
            return original(result, freed, source_key)

        consumer._draw = flaky
        with self.assertRaises(RuntimeError):
            consumer._act([], [])
        rows = self._fresh(
            "SELECT count(*) FROM deliveries"
            " WHERE kind = 'seat.unfilled'")
        self.assertEqual(rows[0], 1)
        row = self._fresh(
            "SELECT refs->>'source_key' FROM deliveries"
            " WHERE kind = 'seat.unfilled'")
        self.assertIn(f"refill:{finished[0]}:", row[0])
