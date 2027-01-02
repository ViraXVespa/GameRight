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
from domainwakekit import DESK, DSN_ENV, REPO, SEAT, _field, _issue, _payload, _pr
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

    def _field_standing(self, number=1855, field="Priority"):
        row = self.db.execute(
            "SELECT f.value FROM issue_field_values f"
            " JOIN issues i ON i.id = f.issue_id"
            " WHERE i.number = %s AND f.field = %s",
            (number, field)).fetchone()
        return row[0] if row else None

    def test_blocker_card_entry_on_the_fields_set(self):
        # The opening itself enters nothing now: the
        # entry is the Priority field's crossing, and
        # a card opened carrying the priority:high
        # LABEL stands unentered until its field moves
        # (the interim the course order states — the
        # filing step sets the field, the backfill
        # records the standing population; GR #3187).
        writes = self.writer.github_webhook(
            "issues", _payload(
                "opened",
                issue=_issue(labels=("priority:high", "task:signal"))))
        self.assertNotIn("wake.blocker-card", writes)
        self.assertEqual(self._wakes(), [])
        # The field set after the card stands in the
        # layer lands the entry, the standing recorded
        # in the same act.
        writes = self.writer.github_webhook(
            "issues", _field("field_added", value="high"))
        self.assertIn("issue.field_recorded:Priority=high", writes)
        self.assertIn("wake.blocker-card", writes)
        self.assertEqual(self._field_standing(), "high")
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        kind, subject, issue_id, pr_id, worker_id, relay_id, refs, disp = rows[0]
        self.assertEqual(subject,
                         f"{REPO}#1855 entered carrying priority:high")
        self.assertIsNotNone(issue_id)
        self.assertIsNone(pr_id)
        self.assertIsNone(worker_id)
        self.assertIsNone(disp)
        self.assertEqual(refs["entered_by"], ["high"])
        self.assertEqual(refs["field"], "Priority")
        self.assertEqual(refs["title"], "the wake surface")
        # A later delivery on the standing card — an
        # edit, a comment — enters nothing twice.
        self.writer.github_webhook(
            "issues", _payload(
                "edited",
                issue=_issue(labels=("priority:critical",))))
        self.writer.github_webhook(
            "issue_comment", _payload(
                "created", issue=_issue(),
                comment={"id": 1, "body": "a note",
                         "user": {"login": "someone"},
                         "created_at": "2026-12-22T09:00:00Z"}))
        self.assertEqual(len(self._wakes()), 1)

    def test_the_crossing_judged_on_the_standing_not_the_word(self):
        # Set and value change arrive under the one
        # word (field_added): the judgment reads the
        # recorded prior against the carried standing,
        # never the word (GR #3187, on GR #3121's
        # discipline). Below the threshold, no entry;
        # the change across it, the entry; a move
        # within the set, no second entry; a move out
        # and a clear, no entry — and the clear retires
        # the record's row, so a later set enters
        # afresh.
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        writes = self.writer.github_webhook(
            "issues", _field("field_added", value="medium"))
        self.assertNotIn("wake.blocker-card", writes)
        self.assertEqual(self._field_standing(), "medium")
        writes = self.writer.github_webhook(
            "issues", _field("field_added", value="high",
                             previous="medium"))
        self.assertIn("wake.blocker-card", writes)
        self.assertEqual(len(self._wakes("blocker-card")), 1)
        writes = self.writer.github_webhook(
            "issues", _field("field_added", value="critical",
                             previous="high"))
        self.assertNotIn("wake.blocker-card", writes)
        self.assertEqual(len(self._wakes("blocker-card")), 1)
        writes = self.writer.github_webhook(
            "issues", _field("field_added", value="medium",
                             previous="critical"))
        self.assertNotIn("wake.blocker-card", writes)
        writes = self.writer.github_webhook(
            "issues", _field("field_added", value="high",
                             previous="medium"))
        self.assertIn("wake.blocker-card", writes)
        self.assertEqual(len(self._wakes("blocker-card")), 2)
        writes = self.writer.github_webhook(
            "issues", _field("field_removed", previous="high"))
        self.assertIn("issue.field_cleared:Priority", writes)
        self.assertNotIn("wake.blocker-card", writes)
        self.assertIsNone(self._field_standing())
        writes = self.writer.github_webhook(
            "issues", _field("field_added", value="critical"))
        self.assertIn("wake.blocker-card", writes)
        self.assertEqual(len(self._wakes("blocker-card")), 3)

    def test_a_field_delivery_as_the_first_landing_enters(self):
        # The field delivery is the card's first
        # landing in the layer: the write upserts the
        # card from the delivery's own issue object,
        # the prior stands absent, and a threshold
        # value enters — the field form of the
        # label form's entered-carrying opening.
        writes = self.writer.github_webhook(
            "issues", _field("field_added", value="critical"))
        self.assertIn("wake.blocker-card", writes)
        rows = self._wakes("blocker-card")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][6]["surface"],
                         "github issues field_added")
        self.assertEqual(rows[0][6]["entered_by"], ["critical"])

    def test_a_prior_disagreement_names_the_hole(self):
        # The carrying states a previous value the
        # record does not hold (GR #3186's second
        # precision): the act's result names the hole,
        # no crossing is judged on the false prior —
        # and the new standing still records, the
        # record healing forward from the platform's
        # own word.
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        self.writer.github_webhook(
            "issues", _field("field_added", value="medium"))
        writes = self.writer.github_webhook(
            "issues", _field("field_added", value="high",
                             previous="low"))
        self.assertIn("issue.field_prior_disagreement:Priority",
                      writes)
        self.assertNotIn("wake.blocker-card", writes)
        self.assertEqual(self._wakes(), [])
        self.assertEqual(self._field_standing(), "high")

    def test_an_unresolvable_carrying_is_named(self):
        # A field delivery carrying no field name —
        # and one carrying a set with no value —
        # records nothing and is named in the act's
        # result, never silently skipped.
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        writes = self.writer.github_webhook(
            "issues", _payload("field_added", issue=_issue()))
        self.assertIn("issue.field_unrecorded:field_added", writes)
        writes = self.writer.github_webhook(
            "issues", _field("field_added"))
        self.assertIn("issue.field_unrecorded:field_added", writes)
        self.assertEqual(self._count("issue_field_values"), 0)
        self.assertEqual(self._wakes(), [])

    def test_severity_records_beside_priority(self):
        # Severity's standing records under the one
        # shape; no derivation judges it here, and
        # Priority's crossing reads its own field only.
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()))
        writes = self.writer.github_webhook(
            "issues", _field("field_added", field="Severity",
                             value="major"))
        self.assertIn("issue.field_recorded:Severity=major", writes)
        self.assertNotIn("wake.blocker-card", writes)
        self.assertEqual(
            self._field_standing(field="Severity"), "major")
        self.assertIsNone(self._field_standing())

    def test_reconciled_delivery_lands_no_entry(self):
        # The population exception, in its named form
        # (GR #3121): a synthesized delivery carries
        # the reconciliation word — the write lands
        # whole (the row, its labels), and no card
        # enters on it, because a reconciliation is not
        # an event. The population's corpus record
        # carries no field values (GR #3187): it
        # neither writes nor clears a field standing.
        writes = self.writer.github_webhook(
            "issues", _payload(
                domainwrite.RECONCILED_ACTION,
                issue=_issue(labels=("priority:high",))))
        self.assertIn("issue.upsert", writes)
        self.assertNotIn("wake.blocker-card", writes)
        self.assertEqual(self._wakes(), [])
        self.assertEqual(self._count("issues"), 1)
        self.assertEqual(self._count("issue_labels"), 1)
        self.assertEqual(self._count("issue_field_values"), 0)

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
