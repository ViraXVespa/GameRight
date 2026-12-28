from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (  # noqa: E402
    domainconsume, domainread, domainschema, domainwrite)
from gameright.signal.domainwrite import (  # noqa: E402
    verification_sweeps, verifications)
from domainwritekit import DSN_ENV, REPO, _issue, _payload
from test_domainverify_3 import _CODEMAP, _ROUTES


@unittest.skipUnless(
    os.environ.get(DSN_ENV),
    f"{DSN_ENV} is not set — no Postgres server stands for this proof")
class VerificationSweepFiringPostgresTests(unittest.TestCase):
    """GR #1579 slice 3's firing specimens: the
    sweep consumer — the derivation's crank standing
    in the layer's consumer chain, woken by the
    layer's own writes (a landing's entry, a
    regression result's recording, any domain write)
    and running the pools their declared intervals
    make due, with no timed poll in the chain. The
    crank's own specimens stand in
    test_domainverify_3.py. Against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_verify_test4"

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
        self._consumers = []
        self.addCleanup(self.db.close)

    def tearDown(self):
        for consumer in self._consumers:
            consumer.listener.db.close()
            consumer.db.close()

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

    def _merge(self, number=2400, body=""):
        pr = {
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
        self.writer.github_webhook(
            "pull_request",
            _payload("closed", pull_request=pr))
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

    def _standing(self, number):
        rows = verifications.standings(
            self.db, self._repo_id(), number)
        return rows[0][11] if rows else None

    # -- the firing, on the layer's own events --

    def _consumer(self, cls):
        import psycopg

        listener_db = psycopg.connect(self.dsn)
        acting_db = psycopg.connect(self.dsn)
        consumer = cls(listener_db, acting_db)
        consumer.listen()
        self._consumers.append(consumer)
        return consumer

    def _wake(self, consumer):
        for _ in range(50):
            consumer.poll(timeout=0.2)
            if consumer.listener.pending:
                return consumer.run_pending()
        self.fail("no notice woke the consumer")

    def test_the_consumer_cranks_the_due_pool_on_a_wake(self):
        self._seed_map()
        self._seed_issue(body="Row (predicted): signal-core\n")
        self._merge(body="Closes #1579")
        verification_sweeps.record_regression(
            self.db, self._repo_id(), "signal", "clean",
            by="the lane's runner")
        self.db.commit()
        self._declare({"unsorted": 60})
        consumer = self._consumer(domainconsume.SweepConsumer)
        # A write of the layer's own — an issue
        # opened — is the event the crank fires on;
        # no clock stands in the chain.
        self._seed_issue(1581, body="another card\n")
        result = self._wake(consumer)
        self.assertEqual(result.pools, ["unsorted"])
        self.assertEqual(result.passed, 1)
        self.assertEqual(self._standing(1579), "verified")
        row = verification_sweeps.last_sweep(self.db, "unsorted")
        self.assertIsNotNone(row)
        self.assertEqual(row[5], 1)

    def test_the_consumer_writes_nothing_when_none_due(self):
        consumer = self._consumer(domainconsume.SweepConsumer)
        self._seed_issue(1581, body="another card\n")
        result = self._wake(consumer)
        self.assertEqual(result.pools, [])
        self.assertEqual(
            self._one("SELECT count(*) FROM verification_sweeps")[0],
            0)


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(os.environ[DSN_ENV])
    return urlunsplit(parts._replace(
        path="/gr_verify_test4"))
