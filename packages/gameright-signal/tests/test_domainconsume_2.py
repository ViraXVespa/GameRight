from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)
from domainconsumekit import DSN_ENV, REPO, _issue, _payload
from test_domainconsume_3 import DomainConsumePostgres_part2
from test_domainconsume_4 import DomainConsumePostgres_part3
from test_domainconsume_16 import DomainConsumePostgres_part4
from test_domainconsume_17 import DomainConsumePostgres_part5


class DomainConsumePostgresTests(unittest.TestCase, DomainConsumePostgres_part2, DomainConsumePostgres_part3, DomainConsumePostgres_part4, DomainConsumePostgres_part5):
    """Consumption over a real Postgres server: the
    consumers wake on the write side's notices and act
    on the standing state, proved on a scratch database
    the run creates. The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server; elsewhere it skips with the reason named,
    in the standing form."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof"
            )
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest("psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_consume_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        from gameright.doc.designdb import schema as design_schema
        from gameright.doc.designdb import stateschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.execute("DROP SCHEMA IF EXISTS design CASCADE")
        self.db.execute("DROP SCHEMA IF EXISTS state CASCADE")
        self.db.commit()
        domainschema.apply_schema(self.db)
        # The read layer's composed views read the
        # state schema's divergence tables (GR #3146):
        # the divergence families' own setUp form,
        # standing here since GR #3187's course found
        # this family's setUp short of it on the
        # pristine base.
        design_schema.apply(self.db)
        self.db.commit()
        stateschema.apply(self.db)
        self.db.commit()
        domainread.apply_read_layer(self.db)
        self.writer = domainwrite.DomainWriter(self.db)
        self._fixtures()
        self._consumers = []

    def tearDown(self):
        for consumer in self._consumers:
            consumer.listener.db.close()
            consumer.db.close()
        self.db.close()

    # -- standing fixtures -------------------------------

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind) VALUES ('GameRight', 'desk')"
            " RETURNING id"
        ).fetchone()[0]
        self.seat = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-seat-a', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id,"
            " door, seat_cap) VALUES (%s, 'GameRight', %s, 'signal.system', 2)",
            (self.desk, self.repo),
        )
        self.issue = db.execute(
            "INSERT INTO issues (repository_id, number, title, milestone)"
            " VALUES (%s, 1768, 'Consumption', 'Signaling') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        self.dependent = db.execute(
            "INSERT INTO issues (repository_id, number, title, blocked_by)"
            " VALUES (%s, 1700, 'A dependent', %s) RETURNING id",
            (self.repo, self.issue),
        ).fetchone()[0]
        db.commit()

    # -- consumer plumbing --------------------------------

    def _consumer(self, cls):
        import psycopg

        listener_db = psycopg.connect(self.dsn)
        acting_db = psycopg.connect(self.dsn)
        consumer = cls(listener_db, acting_db)
        consumer.listen()
        self._consumers.append(consumer)
        self.addCleanup(listener_db.close)
        self.addCleanup(acting_db.close)
        return consumer

    def _wake(self, consumer):
        """Poll until the wake stands, then run the
        cycle it gathered."""
        for _ in range(50):
            consumer.poll(timeout=0.2)
            if consumer.listener.pending:
                return consumer.run_pending()
        self.fail("no notice woke the consumer")

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _deliveries(self):
        return self.db.execute(
            "SELECT desk, kind, summary, refs FROM deliveries ORDER BY id"
        ).fetchall()

    def _claim(self, number, body, author):
        return self.writer.github_webhook(
            "issue_comment",
            _payload("created", issue=_issue(number),
                     comment={"id": 4242, "body": body,
                              "user": {"login": author},
                              "created_at": "2026-12-22T08:30:00Z",
                              "html_url": f"https://github.com/{REPO}/issues/{number}#issuecomment-4242"}))

    # -- the router ----------------------------------------

    def test_claim_take_routes_to_the_holders_desk(self):
        router = self._consumer(domainconsume.BoardRouter)
        self._claim(1768, "/claim", "gr-seat-a")
        result = self._wake(router)
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        desk, kind, summary, refs = rows[0]
        self.assertEqual((desk, kind), ("GameRight", "board.claim"))
        self.assertEqual(refs["agent"], "gr-seat-a")
        self.assertEqual(refs["join"], "claims-derivation")
        self.assertEqual(result.routed, [1])
        # The release routes to the owning desk, read as
        # defaulted in its own refs.
        self._claim(1768, "/release", "gr-seat-a")
        self._wake(router)
        rows = self._deliveries()
        self.assertEqual(len(rows), 2)
        desk, kind, summary, refs = rows[1]
        self.assertEqual(desk, "GameRight")
        self.assertEqual(refs["routed"], "no-holder")
        self.assertEqual(refs["join"], "no-holder-fallback")

    def test_a_rerouted_movement_dedupes(self):
        router = self._consumer(domainconsume.BoardRouter)
        self._claim(1768, "/claim", "gr-seat-a")
        self._wake(router)
        self.assertEqual(len(self._deliveries()), 1)
        # The same movement's notice delivered again (a
        # redelivery at the channel): the standing row
        # is the same delivery fact, no second row.
        source = self._deliveries()[0][3]["source_key"]
        at = float(source.rsplit(":", 1)[-1])
        payload = domainwrite.claim_payload(
            REPO, 1768, "gr-seat-a", "taken", at)
        self.db.execute("SELECT pg_notify('gameright_claims', %s)",
                        (payload,))
        self.db.commit()
        result = self._wake(router)
        self.assertEqual(result.deduped, 1)
        self.assertEqual(len(self._deliveries()), 1)


    # -- silence -------------------------------------------


    # -- the reconciler -------------------------------------

    def _wake_reconciler(self, reconciler):
        self.writer.worker_event({
            "type": "worker.started", "worker": "gr-waker",
            "occurred_at": 1766000000.0, "repo": "", "refs": {}})
        return self._wake(reconciler)


    # -- the wiring consumer ---------------------------------

    def _wiring_trigger(self, desk="GameRight"):
        self.db.execute(
            "INSERT INTO triggers (name, config) VALUES ('issue-closed', %s)",
            ('{"watch": {"panel": "issues", "repo": "' + REPO + '",'
             ' "number": 1768, "field": "state", "equals": "closed"},'
             ' "deliver": {"desk": "' + desk + '",'
             ' "kind": "wiring.fired",'
             ' "summary": "GameRight#1768 closed"}}',))
        self.db.commit()

    def _wake_wiring(self, wiring):
        self.writer.worker_event({
            "type": "worker.started", "worker": "gr-waker",
            "occurred_at": 1766000000.0, "repo": "", "refs": {}})
        return self._wake(wiring)
