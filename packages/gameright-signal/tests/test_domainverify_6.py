from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (  # noqa: E402
    domainread, domainschema, domainwrite)
from gameright.signal.domainwrite import (  # noqa: E402
    verification_assignments, verifications)
from domainwritekit import DSN_ENV, REPO, _issue, _payload
from test_domainverify_7 import VerificationAssignmentCrank


@unittest.skipUnless(
    os.environ.get(DSN_ENV),
    f"{DSN_ENV} is not set — no Postgres server stands for this proof")
class VerificationAssignmentPostgresTests(
        unittest.TestCase, VerificationAssignmentCrank):
    """GR #1579 slice 4's specimens: the verification
    assignment — the candidates (the derivation's own
    reading: an issue's newest entry carrying an
    outcome no assignment row stands for; an
    unoutcomed entry and a superseded entry's outcome
    are never candidates), the assignment record (one
    row per act, the entry assigned once, a foreign
    act refused), and the record's read. The crank's
    specimens stand as a part in
    test_domainverify_7.py, the assignment consumer's
    firing in test_domainverify_8.py. Against one
    scratch database, in the domain suites' form."""

    _scratch = "gr_verify_test6"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch_dsn()
        maint = psycopg.connect(
            os.environ[DSN_ENV], autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(
            os.environ[DSN_ENV], autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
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
        self.addCleanup(self.db.close)

    # -- standing reads and seeds --

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _repo_id(self):
        return self._one(
            "SELECT id FROM repositories WHERE owner = %s"
            " AND name = %s",
            tuple(REPO.split("/", 1)))[0]

    def _seed_issue(self, number=1579, labels=(), body=""):
        issue = _issue(number, labels=labels)
        issue["body"] = body
        self.writer.github_webhook(
            "issues", _payload("opened", issue=issue))
        self.db.commit()

    def _pr(self, number=2400, body=""):
        return {
            "number": number, "title": "the landing PR",
            "state": "closed", "merged": True,
            "merged_at": "2026-12-22T10:00:00Z",
            "merge_commit_sha": "def5678",
            "head": {"sha": "abc1234"}, "draft": False,
            "body": body,
            "html_url": f"https://github.com/{REPO}/pull/{number}",
            "created_at": "2026-12-22T08:00:00Z",
            "updated_at": "2026-12-22T08:05:00Z",
        }

    def _merge(self, number=2400, body=""):
        self.writer.github_webhook(
            "pull_request",
            _payload("closed", pull_request=self._pr(number, body)))
        self.db.commit()

    def _outcome(self, number=1579, outcome="passed",
                 by="the desk", note=None):
        row = verifications.record_outcome(
            self.db, self._repo_id(), number, outcome,
            by=by, note=note)
        self.db.commit()
        return row

    def _land(self, number=1579, pr=2400, body=None):
        self._seed_issue(number)
        self._merge(
            pr, body if body is not None
            else f"Closes #{number}")

    # -- the candidates --

    def test_candidate_stands_from_the_outcome(self):
        self._land()
        self.assertEqual(
            verification_assignments.unassigned(self.db), [])
        self._outcome(
            note="the unsorted sweep: door signal's"
                 " regression record #3 stands clean"
                 " since the entry")
        rows = verification_assignments.unassigned(self.db)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row[3], REPO)
        self.assertEqual(row[4], 1579)
        self.assertFalse(row[5])
        self.assertEqual(row[7], "passed")
        self.assertEqual(row[8], "the desk")
        self.assertEqual(
            row[9],
            "the unsorted sweep: door signal's"
            " regression record #3 stands clean"
            " since the entry")
        self.assertEqual(row[10], 2400)

    def test_partial_candidate_carries_its_remainder(self):
        self._land(
            body="Partial: #1579 — the rest stands staged")
        self._outcome()
        rows = verification_assignments.unassigned(self.db)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0][5])
        self.assertEqual(rows[0][6], "the rest stands staged")

    def test_superseded_outcome_is_never_a_candidate(self):
        self._land()
        self._outcome(outcome="passed")
        self._merge(2401, body="Closes #1579")
        self.assertEqual(
            verification_assignments.unassigned(self.db), [])
        self._outcome(outcome="failed")
        rows = verification_assignments.unassigned(self.db)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][7], "failed")
        self.assertEqual(rows[0][10], 2401)

    # -- the record --

    def test_record_assignment_stands_once(self):
        self._land()
        self._outcome()
        candidate = verification_assignments.unassigned(
            self.db)[0]
        row = verification_assignments.record_assignment(
            self.db, candidate[0], candidate[1],
            candidate[2], "closed",
            address="https://github.com/x/issues/1579")
        self.db.commit()
        self.assertEqual(row[4], "closed")
        self.assertEqual(row[6], "https://github.com/x/issues/1579")
        again = verification_assignments.record_assignment(
            self.db, candidate[0], candidate[1],
            candidate[2], "returned",
            address="https://github.com/x/other")
        self.db.commit()
        self.assertEqual(again[0], row[0])
        self.assertEqual(again[4], "closed")
        self.assertEqual(
            self._one(
                "SELECT count(*) FROM"
                " verification_assignments")[0], 1)
        self.assertEqual(
            verification_assignments.unassigned(self.db), [])

    def test_record_assignment_refuses_a_foreign_act(self):
        self._land()
        self._outcome()
        candidate = verification_assignments.unassigned(
            self.db)[0]
        with self.assertRaises(ValueError):
            verification_assignments.record_assignment(
                self.db, candidate[0], candidate[1],
                candidate[2], "closed-ish")
        self.db.rollback()
        self.assertEqual(
            self._one(
                "SELECT count(*) FROM"
                " verification_assignments")[0], 0)

    def test_assignments_read_names_each_act(self):
        self._land()
        self._outcome()
        self._land(1580, 2401)
        self._outcome(1580, outcome="failed")
        for candidate in verification_assignments.unassigned(
                self.db):
            act = ("closed" if candidate[7] == "passed"
                   else "returned")
            verification_assignments.record_assignment(
                self.db, candidate[0], candidate[1],
                candidate[2], act,
                address="https://github.com/x/a")
        self.db.commit()
        rows = verification_assignments.assignments(self.db)
        self.assertEqual(len(rows), 2)
        by_number = {r[3]: r for r in rows}
        self.assertEqual(by_number[1579][2], REPO)
        self.assertEqual(by_number[1579][4], "closed")
        self.assertEqual(by_number[1580][4], "returned")
        self.assertEqual(
            verification_assignments.assignments(
                self.db, 999999), [])


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(os.environ[DSN_ENV])
    return urlunsplit(parts._replace(
        path="/gr_verify_test6"))
