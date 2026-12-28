from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (  # noqa: E402
    domainread, domainschema, domainwrite)
from gameright.signal.domainwrite import (  # noqa: E402
    verification_crank, verification_pools,
    verification_sweeps, verifications)
from domainwritekit import DSN_ENV, REPO, _issue, _payload
from test_domainverify_5 import VerificationSweepsCrank


_ROUTES = """\
version: 1
doors:
  signal:
    file: docs/signal.md
    read_when: signal work
    systems: [signal-core]
    jobs:
      sweep: docs/signal.md
"""

_CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| signal-core — the signal system | `packages/gameright-signal/src/` |
"""


@unittest.skipUnless(
    os.environ.get(DSN_ENV),
    f"{DSN_ENV} is not set — no Postgres server stands for this proof")
class VerificationSweepsPostgresTests(
        unittest.TestCase, VerificationSweepsCrank):
    """GR #1579 slice 3's specimens: the verification
    sweeps — the regression record's home (the
    recording act and its refusals), the sweep
    configuration read from its declaration in the
    triggers ledger (never a constant), the due
    read against the sweep record, the crank (a
    pool's members grouped by the door their faces
    derive from the layer's held facts, judged by
    the door's newest regression record since their
    entry: clean passes, regressed fails, no record
    since the entry leaves the member standing, a
    door unread leaves it standing counted unread).
    The crank's specimens stand as a part in
    test_domainverify_5.py, the sweep consumer's
    firing in test_domainverify_4.py. Against one
    scratch database, in the domain suites' form."""

    _scratch = "gr_verify_test3"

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

    def _seed_map(self):
        payload = {
            "ref": "refs/heads/main",
            "before": "a" * 40, "after": "b" * 40,
            "forced": False,
            "commits": [{"id": "b" * 40, "added": [],
                         "removed": [],
                         "modified": ["design/routes.yaml",
                                      "design/code-map.md"]}],
            "pusher": {"name": "ViraXVespa"},
            "sender": {"login": "ViraXVespa"},
            "repository": {"full_name": REPO,
                           "default_branch": "main"},
            "documents": {
                "design/routes.yaml":
                    {"body": _ROUTES, "sha": "c" * 40},
                "design/code-map.md":
                    {"body": _CODEMAP, "sha": "d" * 40}},
        }
        self.writer.github_webhook("push", payload)
        self.db.commit()

    def _declare(self, intervals):
        import json

        self.db.execute(
            "INSERT INTO triggers (name, config)"
            " VALUES (%s, %s)",
            ("verification-sweep",
             json.dumps({"intervals": intervals})))
        self.db.commit()

    def _record(self, door="signal", verdict="clean",
                by="the lane's runner"):
        row = verification_sweeps.record_regression(
            self.db, self._repo_id(), door, verdict, by=by)
        self.db.commit()
        return row

    def _standing(self, number):
        rows = verifications.standings(
            self.db, self._repo_id(), number)
        return rows[0][11] if rows else None

    # -- the regression record's home --

    def test_regression_record_stands_by_its_act(self):
        self._seed_issue()
        row = self._record(verdict="regressed")
        self.assertEqual(row[2], "signal")
        self.assertEqual(row[3], "regressed")
        self.assertEqual(row[4], "the lane's runner")
        standing = verification_sweeps.regression_standing(
            self.db, self._repo_id())
        self.assertEqual(len(standing), 1)
        self.assertEqual(standing[0][1], "signal")
        self.assertEqual(standing[0][2], 1)
        self.assertEqual(standing[0][3], "regressed")

    def test_regression_record_refuses_and_writes_nothing(self):
        self._seed_issue()
        with self.assertRaises(ValueError):
            verification_sweeps.record_regression(
                self.db, self._repo_id(), "signal",
                "sideways", by="the lane's runner")
        self.db.rollback()
        with self.assertRaises(ValueError):
            verification_sweeps.record_regression(
                self.db, self._repo_id(), "signal",
                "clean", by="")
        self.db.rollback()
        with self.assertRaises(ValueError):
            verification_sweeps.record_regression(
                self.db, self._repo_id(), " ", "clean",
                by="the lane's runner")
        self.db.rollback()
        row = verification_sweeps.record_regression(
            self.db, 999999, "signal", "clean",
            by="the lane's runner")
        self.db.commit()
        self.assertIsNone(row)
        self.assertEqual(
            self._one("SELECT count(*) FROM regression_records")[0],
            0)

    # -- the configuration and the due read --

    def test_no_declaration_no_pool_is_due(self):
        self._seed_issue()
        self._merge(body="Closes #1579")
        self.assertEqual(
            verification_sweeps.sweep_configuration(self.db), {})
        self.assertEqual(verification_sweeps.due_pools(self.db), [])
        with self.assertRaises(ValueError):
            verification_crank.crank_pool(self.db, "unsorted")
        self.db.rollback()
        self.assertEqual(
            verification_crank.crank_due(self.db), [])
        self.assertEqual(
            self._one("SELECT count(*) FROM verification_sweeps")[0],
            0)

    def test_due_read_follows_the_declaration_and_the_record(self):
        self._declare({"unsorted": 3600})
        self.assertEqual(
            verification_sweeps.due_pools(self.db), ["unsorted"])
        verification_crank.crank_due(self.db)
        self.db.commit()
        # Inside the declared interval: not due.
        self.assertEqual(verification_sweeps.due_pools(self.db), [])
        # The interval elapsed, by the record's own
        # standing: due again.
        self.db.execute(
            "UPDATE verification_sweeps"
            " SET swept_at = swept_at - interval '3601 seconds'")
        self.db.commit()
        self.assertEqual(
            verification_sweeps.due_pools(self.db), ["unsorted"])

    def test_undeclared_pool_is_never_due(self):
        self._declare({"human": 60})
        self.assertEqual(
            verification_sweeps.due_pools(self.db), ["human"])
        self.assertEqual(
            verification_sweeps.sweep_configuration(self.db),
            {"human": 60})


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(os.environ[DSN_ENV])
    return urlunsplit(parts._replace(
        path="/gr_verify_test3"))
