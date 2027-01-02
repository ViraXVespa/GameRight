from __future__ import annotations
from domainwakekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (  # noqa: E402
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)
from domainwakekit import DESK, DSN_ENV, REPO, SEAT, _issue, _payload, _pr
from test_domainwake_3 import DomainWakePostgres_part2
from test_domainwake_4 import DomainWakePostgres_part3
from test_domainwake_5 import DomainWakePostgres_part4
from test_domainwake_6 import DomainWakePostgres_part5


class DomainWakePostgresTests(unittest.TestCase, DomainWakePostgres_part2, DomainWakePostgres_part3, DomainWakePostgres_part4, DomainWakePostgres_part5):
    """The wake surface over a real Postgres server, in
    the domain tests' standing form: the class stands
    only where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch
    database on; elsewhere it skips with the reason
    named."""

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

        cls._scratch = f"gr_wake_test_{uuid.uuid4().hex[:12]}"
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
        self._extra = []
        self.addCleanup(self._close_extra)

    def _close_extra(self):
        for conn in self._extra:
            conn.close()
        self.db.close()

    def _connect(self):
        import psycopg

        conn = psycopg.connect(self.dsn)
        self._extra.append(conn)
        return conn

    # -- standing reads --

    def _wakes(self, kind=None):
        if kind is None:
            return self.db.execute(
                "SELECT kind, subject, issue_id, pull_request_id,"
                " worker_id, relay_id, refs, disposition"
                " FROM wake_entries ORDER BY id").fetchall()
        return self.db.execute(
            "SELECT kind, subject, issue_id, pull_request_id,"
            " worker_id, relay_id, refs, disposition"
            " FROM wake_entries WHERE kind = %s ORDER BY id",
            (kind,)).fetchall()

    def _count(self, table):
        return self.db.execute(
            f"SELECT count(*) FROM {table}").fetchone()[0]

    def _seed_desk_and_seat(self):
        desk = self.db.execute(
            "INSERT INTO workers (name, kind) VALUES (%s, 'desk')"
            " RETURNING id", (DESK,)).fetchone()[0]
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES (%s, 'seat', %s) RETURNING id",
            (SEAT, desk)).fetchone()[0]
        self.db.commit()
        return desk, seat

    # -- class 1: a blocker-class card entered --

    def test_blocker_card_at_its_opening(self):
        writes = self.writer.github_webhook(
            "issues", _payload(
                "opened",
                issue=_issue(labels=("priority:high", "task:signal"))))
        self.assertIn("wake.blocker-card", writes)
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        kind, subject, issue_id, pr_id, worker_id, relay_id, refs, disp = rows[0]
        self.assertEqual(subject,
                         f"{REPO}#1855 entered carrying priority:high")
        self.assertIsNotNone(issue_id)
        self.assertIsNone(pr_id)
        self.assertIsNone(worker_id)
        self.assertIsNone(disp)
        self.assertEqual(refs["entered_by"], ["priority:high"])
        self.assertEqual(refs["title"], "the wake surface")

    def test_blocker_card_at_the_labeling_that_enters_it(self):
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        self.assertEqual(self._wakes(), [])
        writes = self.writer.github_webhook(
            "issues", _payload(
                "labeled",
                label={"name": "priority:critical"},
                issue=_issue(labels=("priority:critical",))))
        self.assertIn("wake.blocker-card", writes)
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][7], None)
        self.assertIn("priority:critical", rows[0][1])
        # A later delivery on the standing card — an
        # edit, a comment — enters nothing twice.
        self.writer.github_webhook(
            "issues", _payload(
                "edited",
                issue=_issue(labels=("priority:critical",))))
        self.writer.github_webhook(
            "issue_comment", _payload(
                "created", issue=_issue(labels=("priority:critical",)),
                comment={"id": 1, "body": "a note",
                         "user": {"login": "someone"},
                         "created_at": "2026-12-22T09:00:00Z"}))
        self.assertEqual(len(self._wakes()), 1)

    def test_blocker_card_entry_judged_on_the_first_landing(self):
        # The platform's own order on an opening (GR
        # #3121, proved at the delivery record): the
        # status_changed delivery lands first, carrying
        # the issue with its priority label, and upserts
        # both; opened and labeled follow. The entry is
        # judged on the crossing wherever the write side
        # lands it — the first landing enters the card,
        # and the deliveries after it, reading the label
        # already standing, enter nothing twice.
        writes = self.writer.github_webhook(
            "issues", _payload(
                "status_changed",
                issue=_issue(labels=("priority:high", "task:signal"))))
        self.assertIn("wake.blocker-card", writes)
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][6]["surface"],
                         "github issues status_changed")
        self.assertEqual(rows[0][6]["entered_by"], ["priority:high"])
        for action in ("opened", "labeled"):
            writes = self.writer.github_webhook(
                "issues", _payload(
                    action,
                    issue=_issue(
                        labels=("priority:high", "task:signal"))))
            self.assertNotIn("wake.blocker-card", writes)
        self.assertEqual(len(self._wakes("blocker-card")), 1)

    def test_blocker_card_entry_on_a_later_status_changed(self):
        # A standing card the label reaches first
        # through a delivery whose word is neither
        # opened nor labeled: the crossing is judged on
        # that landing, and the labeled delivery after
        # it enters nothing twice.
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        self.assertEqual(self._wakes(), [])
        writes = self.writer.github_webhook(
            "issues", _payload(
                "status_changed",
                issue=_issue(labels=("priority:critical",))))
        self.assertIn("wake.blocker-card", writes)
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        self.assertIn("priority:critical", rows[0][1])
        writes = self.writer.github_webhook(
            "issues", _payload(
                "labeled",
                label={"name": "priority:critical"},
                issue=_issue(labels=("priority:critical",))))
        self.assertNotIn("wake.blocker-card", writes)
        self.assertEqual(len(self._wakes("blocker-card")), 1)

    def test_reconciled_delivery_lands_no_entry(self):
        # The population exception, in its named form
        # (GR #3121): a synthesized delivery carries
        # the reconciliation word — the write lands
        # whole (the row, its labels), and no card
        # enters on it, because a reconciliation is not
        # an event.
        writes = self.writer.github_webhook(
            "issues", _payload(
                domainwrite.RECONCILED_ACTION,
                issue=_issue(labels=("priority:high",))))
        self.assertIn("issue.upsert", writes)
        self.assertNotIn("wake.blocker-card", writes)
        self.assertEqual(self._wakes(), [])
        self.assertEqual(self._count("issues"), 1)
        self.assertEqual(self._count("issue_labels"), 1)

    def test_a_card_outside_the_class_lands_no_row(self):
        self.writer.github_webhook(
            "issues", _payload(
                "opened", issue=_issue(labels=("task:signal",))))
        self.assertEqual(self._wakes(), [])

    def test_blocked_by_entered_lands_its_row(self):
        writes = self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_added",
                blocked_issue=_issue(1855),
                blocking_issue=_issue(1700),
                blocked_issue_id=111, blocking_issue_id=222,
                blocking_issue_repo={"full_name": REPO}))
        self.assertIn("wake.blocker-card", writes)
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            rows[0][1],
            f"{REPO}#1855 stands blocked by {REPO}#1700 — entered")
        self.assertEqual(rows[0][6]["blocked_by_number"], 1700)

    # -- class 2: a pull request opened outside the house --

    def test_outside_opening_lands_its_row(self):
        writes = self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=_pr()))
        self.assertIn("wake.outside-pr", writes)
        rows = self._wakes("outside-pr")
        self.assertEqual(len(rows), 1)
        self.assertIsNotNone(rows[0][3])
        self.assertEqual(rows[0][6]["branch"], "grok/1845-db-read")
        self.assertEqual(rows[0][6]["author"], "ViraXVespa")


    # -- class 3: a worker standing stopped --


    # -- class 4: a finish whose seat stands unrefilled --


    # -- the wake itself: the NOTIFY at commit --


    # -- the disposition: the row's close --


    # -- the read layer carries the rows --


    # -- class 5: a staged grouping's discharge (GR #1890) --

    def _stage_grouping(self, umbrella=1900, member=1901,
                        blocker=1700):
        """A staged grouping on the board's own events:
        an umbrella, its member under it by parentage,
        and the member standing blocked by the blocker
        card."""
        for number in (umbrella, member, blocker):
            self.writer.github_webhook(
                "issues", _payload("opened", issue=_issue(number)))
        self.writer.github_webhook(
            "sub_issues", _payload(
                "parent_issue_added",
                sub_issue=_issue(member), parent_issue=_issue(umbrella),
                sub_issue_id=111, parent_issue_id=333,
                parent_issue_repo={"full_name": REPO}))
        self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_added",
                blocked_issue=_issue(member),
                blocking_issue=_issue(blocker),
                blocked_issue_id=111, blocking_issue_id=222,
                blocking_issue_repo={"full_name": REPO}))

    def _issue_id(self, number):
        return self.db.execute(
            "SELECT id FROM issues WHERE number = %s",
            (number,)).fetchone()[0]

    def _blocked_by(self, number):
        return self.db.execute(
            "SELECT blocked_by FROM issues WHERE number = %s",
            (number,)).fetchone()[0]
