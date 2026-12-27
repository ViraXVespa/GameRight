from __future__ import annotations
from domainorderkit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (domainconsume, domainorder,
                              domainread, domainschema,
                              domainshadow, domainwrite)
from domainorderkit import DSN_ENV
from test_domainorder_3 import DomainOrderPostgres_part2


class DomainOrderPostgresTests(unittest.TestCase, DomainOrderPostgres_part2):
    """The order over a real Postgres server, proved
    on a scratch database the run creates, in the
    refill specimens' fixture form."""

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

        cls._scratch = f"gr_order_test_{uuid.uuid4().hex[:12]}"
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

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.writer = domainwrite.DomainWriter(self.db)
        self._consumers = []
        self.repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = self.db.execute(
            "INSERT INTO workers (name, kind) VALUES ('GameRight', 'desk')"
            " RETURNING id"
        ).fetchone()[0]
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id,"
            " door, seat_cap) VALUES (%s, 'GameRight', %s, NULL, NULL)",
            (self.desk, self.repo),
        )
        self.db.commit()

    def tearDown(self):
        for consumer in self._consumers:
            consumer.listener.db.close()
            consumer.db.close()
        self.db.close()

    # -- the world --

    def _seat(self, name):
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES (%s, 'seat', %s) RETURNING id",
            (name, self.desk),
        ).fetchone()[0]
        self.db.commit()
        return seat

    def _issue(self, number, state="open", labels=(), body=""):
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state, body)"
            " VALUES (%s, %s, 'the work', %s, %s) RETURNING id",
            (self.repo, number, state, body),
        ).fetchone()[0]
        for label in labels:
            self.db.execute(
                "INSERT INTO issue_labels (issue_id, label)"
                " VALUES (%s, %s)",
                (issue, label),
            )
        self.db.commit()
        return issue

    def _order(self, number, labels=(), body=""):
        return self._issue(
            number, labels=("house-order", *labels), body=body)

    def _tree(self, name="wt-1"):
        tree = self.db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id, preparation,"
            " state, taken_at)"
            " VALUES (%s, %s, %s, 'clean tree at the base', 'taken',"
            " clock_timestamp()) RETURNING id",
            (name, f"/tmp/{name}", self.repo),
        ).fetchone()[0]
        self.db.commit()
        return tree

    def _grouping(self, umbrella_number, member_numbers,
                  umbrella_labels=(), member_labels=()):
        umbrella = self._issue(umbrella_number, labels=umbrella_labels)
        members = []
        for number in member_numbers:
            member = self._issue(number, labels=member_labels)
            self.db.execute(
                "UPDATE issues SET parent_id = %s WHERE id = %s",
                (umbrella, member),
            )
            members.append(member)
        self.db.commit()
        return umbrella, members

    def _claimless_job(self, seat, issue):
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door)"
            " VALUES (%s, %s, 'GameRight', '') RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        self.db.commit()
        return job

    def _finish(self, name, at=5000.0):
        return self.writer.worker_event({
            "type": "worker.finished", "worker": name,
            "occurred_at": at, "sub_contact": "GameRight", "door": "",
            "refs": {"proof_ref": "the landing"},
        })

    def _consumer(self):
        import psycopg

        listener_db = psycopg.connect(self.dsn)
        acting_db = psycopg.connect(self.dsn)
        consumer = domainconsume.RefillConsumer(listener_db, acting_db)
        consumer.listen()
        self._consumers.append(consumer)
        self.addCleanup(listener_db.close)
        self.addCleanup(acting_db.close)
        return consumer

    def _wake(self, consumer):
        for _ in range(50):
            consumer.poll(timeout=0.2)
            if consumer.listener.pending:
                return consumer.run_pending()
        self.fail("no notice woke the consumer")

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _refill_world(self, umbrella_number, member_numbers, **grouping_kw):
        """A finisher whose finish frees the seat, a
        waiting seat, a grouping, and a tree: the
        refill specimen's standing world."""
        finisher = self._seat("gr-finisher")
        done = self._issue(1901, state="closed")
        self._claimless_job(finisher, done)
        waiting = self._seat("gr-waiting")
        umbrella, members = self._grouping(
            umbrella_number, member_numbers, **grouping_kw)
        self._tree("wt-1")
        self.db.commit()
        return waiting, umbrella, members

    def _run_refill(self):
        consumer = self._consumer()
        self._finish("gr-finisher")
        return self._wake(consumer)

    # -- the consumer's read --

    def test_an_in_pool_pick_seats_under_a_standing_order(self):
        self._order(1950, labels=("pool:task:signal",))
        waiting, _umbrella, members = self._refill_world(
            1951, [1952], member_labels=("task:signal",))
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (waiting,))


    # -- the read surface --


    # -- nonconformance --
