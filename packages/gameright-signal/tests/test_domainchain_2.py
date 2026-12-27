from __future__ import annotations
from domainchainkit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainschema,
    domainshadow,
)
from domainchainkit import DSN_ENV, _declares
from test_domainchain_3 import DomainChainPostgres_part2
from test_domainchain_4 import DomainChainPostgres_part3


class DomainChainPostgresTests(unittest.TestCase, DomainChainPostgres_part2, DomainChainPostgres_part3):
    """The chain reading over a real Postgres server,
    proved on a scratch database the run creates, in
    the shadow specimens' fixture form."""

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

        cls._scratch = f"gr_chain_test_{uuid.uuid4().hex[:12]}"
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

    def _issue(self, number, state="open", body=""):
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state, body)"
            " VALUES (%s, %s, 'the work', %s, %s) RETURNING id",
            (self.repo, number, state, body),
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

    def _landed(self, finisher, number, body=""):
        """A landed issue and the finished Job that
        names it the finisher's landing."""
        landed = self._issue(number, state="closed", body=body)
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door,"
            " finished_at, outcome) VALUES (%s, %s, 'GameRight', '',"
            " clock_timestamp(), 'finished')",
            (finisher, landed),
        )
        self.db.commit()
        return landed

    def _compute_chain(self, seat, freed):
        row_id = domainshadow.compute_and_record_chain(
            self.db, desk="GameRight", freed_worker_id=freed,
            seat_worker_id=seat)
        self.db.commit()
        return row_id

    def _row(self, row_id):
        return self.db.execute(
            "SELECT id, experiment, grouping_issue_id, member_issue_id,"
            " pick, leg, grade, grade_detail FROM assignment_shadow"
            " WHERE id = %s", (row_id,)).fetchone()

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    # -- the computation --

    def test_the_declared_successor_draws_loose(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        landed = self._landed(finisher, 2001, body=_declares(2003))
        successor = self._issue(2003)
        _umbrella, _members = self._grouping(2002, [2004])
        tree = self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, experiment, grouping_id, member, pick, leg, grade, _d = \
            self._row(row_id)
        self.assertEqual(experiment, "chain-reading")
        self.assertIsNone(leg)
        self.assertIsNone(member)
        self.assertIsNone(grouping_id)
        self.assertIsNone(grade)
        self.assertEqual(pick["form"], "loose-card")
        self.assertEqual(pick["declared_from"], landed)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], [successor])
        self.assertEqual(pick["members"][0]["worktree_name"], "wt-1")
        # Nothing the computation took stands.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (successor,)), (None,))
        self.assertEqual(
            self._one("SELECT state, job_id FROM worktree_queue"
                      " WHERE id = %s", (tree,)), ("taken", None))
        self.assertEqual(
            self._one("SELECT count(*) FROM work_records"
                      " WHERE finished_at IS NULL"), (0,))
        self.assertEqual(
            self._one("SELECT count(*) FROM deliveries"), (0,))

    def test_a_grouping_member_successor_draws_loose_not_whole(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2004))
        umbrella, members = self._grouping(2002, [2004, 2005])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertEqual(pick["form"], "loose-card")
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], [members[0]])


    # -- the narrowed draw --


    # -- the grading --

    def _chain_pick_row(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2003))
        successor = self._issue(2003)
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        return row_id, successor

    def _grade(self, row_id, actual):
        graded = domainshadow.grade_row(self.db, row_id, actual)
        self.db.commit()
        self.assertTrue(graded)
        return self._row(row_id)
