from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (  # noqa: E402
    domainconsume, domainread, domainschema, domainwrite)
from gameright.signal.domainwrite import verifications
from domainwritekit import DSN_ENV, REPO, _issue, _payload
from test_domainverify_7 import _Platform


@unittest.skipUnless(
    os.environ.get(DSN_ENV),
    f"{DSN_ENV} is not set — no Postgres server stands for this proof")
class VerificationAssignmentFiringPostgresTests(
        unittest.TestCase):
    """GR #1579 slice 4's firing specimens: the
    assignment consumer — the outcome's platform
    consequence standing in the layer's consumer
    chain, woken by the layer's own writes (an
    outcome's recording is a domain write, as is
    every landing and sweep the outcomes follow) and
    assigning the candidates standing unassigned at
    the asking, with no timed poll in the chain. The
    crank's own specimens stand in
    test_domainverify_6.py and its part. Against one
    scratch database, in the domain suites' form."""

    _scratch = "gr_verify_test8"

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

    def _seed_issue(self, number=1579, body=""):
        issue = _issue(number)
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

    # -- the firing, on the layer's own events --

    def _consumer(self, run):
        import psycopg

        listener_db = psycopg.connect(self.dsn)
        acting_db = psycopg.connect(self.dsn)
        consumer = domainconsume.AssignmentConsumer(
            listener_db, acting_db, run=run)
        consumer.listen()
        self._consumers.append(consumer)
        return consumer

    def _wake(self, consumer):
        for _ in range(50):
            consumer.poll(timeout=0.2)
            if consumer.listener.pending:
                return consumer.run_pending()
        self.fail("no notice woke the consumer")

    def test_the_consumer_assigns_on_a_wake(self):
        self._seed_issue()
        self._merge(body="Closes #1579")
        verifications.record_outcome(
            self.db, self._repo_id(), 1579, "passed",
            by="verification-sweep")
        self.db.commit()
        platform = _Platform({1579: "OPEN"})
        consumer = self._consumer(platform)
        # A write of the layer's own — an issue
        # opened — is the event the assignment fires
        # on; no clock stands in the chain.
        self._seed_issue(1581, body="another card\n")
        result = self._wake(consumer)
        self.assertEqual(
            result.assigned,
            [(f"{REPO}#1579", "closed",
              f"https://github.com/{REPO}/issues/1579")])
        self.assertEqual(result.refused, [])
        self.assertEqual(platform.states[1579], "CLOSED")
        self.assertEqual(
            self._one(
                "SELECT count(*) FROM"
                " verification_assignments")[0], 1)

    def test_the_consumer_writes_nothing_when_none_stand(self):
        platform = _Platform({})
        consumer = self._consumer(platform)
        self._seed_issue(1581, body="another card\n")
        result = self._wake(consumer)
        self.assertEqual(result.assigned, [])
        self.assertEqual(result.refused, [])
        self.assertEqual(platform.calls, [])
        self.assertEqual(
            self._one(
                "SELECT count(*) FROM"
                " verification_assignments")[0], 0)


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(os.environ[DSN_ENV])
    return urlunsplit(parts._replace(
        path="/gr_verify_test8"))
