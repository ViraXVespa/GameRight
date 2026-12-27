from __future__ import annotations
from domainshadowkit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (  # noqa: E402
    domainconsume,
    domainread,
    domainschema,
    domainshadow,
    domainwrite,
)
from domainshadowkit import DSN_ENV
from test_domainshadow_3 import DomainShadowPostgres_part2
from test_domainshadow_4 import DomainShadowPostgres_part3


class DomainShadowPostgresTests(unittest.TestCase, DomainShadowPostgres_part2, DomainShadowPostgres_part3):
    """The shadow discipline over a real Postgres
    server, proved on a scratch database the run
    creates, in the refill specimens' fixture form."""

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

        cls._scratch = f"gr_shadow_test_{uuid.uuid4().hex[:12]}"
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

    def _issue(self, number, state="open"):
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state)"
            " VALUES (%s, %s, 'the work', %s) RETURNING id",
            (self.repo, number, state),
        ).fetchone()[0]
        self.db.commit()
        return issue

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

    def _grouping(self, umbrella_number, member_numbers):
        umbrella = self._issue(umbrella_number)
        members = []
        for number in member_numbers:
            member = self._issue(number)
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

    def _shadow_rows(self):
        return self.db.execute(
            "SELECT id, experiment, grouping_issue_id, member_issue_id,"
            " pick, leg, grade, grade_detail FROM assignment_shadow"
            " ORDER BY id").fetchall()

    def _compute(self, seat):
        row_id = domainshadow.compute_and_record(
            self.db, experiment=domainshadow.EXPERIMENT_STANDING_DRAW,
            desk="GameRight", freed_worker_id=seat, seat_worker_id=seat)
        self.db.commit()
        return row_id

    # -- the proofs --

    def test_a_computation_leaves_no_standing_writes(self):
        waiting = self._seat("gr-waiting")
        umbrella, members = self._grouping(1900, [1926])
        tree = self._tree("wt-1")
        row_id = self._compute(waiting)
        # The record stands, with the pick named whole.
        rows = self._shadow_rows()
        self.assertEqual(len(rows), 1)
        _id, experiment, grouping_id, _member, pick, leg, grade, _d = rows[0]
        self.assertEqual(_id, row_id)
        self.assertEqual(experiment, "standing-draw")
        self.assertEqual(grouping_id, umbrella)
        self.assertIsNone(leg)
        self.assertIsNone(grade)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)
        self.assertEqual(pick["members"][0]["worktree_name"], "wt-1")
        # And nothing the computation took stands: no
        # claim, the tree standing taken and unlinked as
        # its dispatch left it, no Job,
        # no delivery.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (None,))
        self.assertEqual(
            self._one("SELECT state, job_id FROM worktree_queue"
                      " WHERE id = %s", (tree,)), ("taken", None))
        self.assertEqual(
            self._one("SELECT count(*) FROM work_records"), (0,))
        self.assertEqual(
            self._one("SELECT count(*) FROM deliveries"), (0,))


    def _hand_seating(self, seat, issue):
        """A seating standing by a surface's own hand,
        in the write side's form: the claim pair on the
        issue's row and the seat's open Job over it,
        committed as its own act."""
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (seat, issue))
        self._claimless_job(seat, issue)
        self.db.commit()
