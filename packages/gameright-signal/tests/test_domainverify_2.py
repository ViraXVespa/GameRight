from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402
from gameright.signal.domainwrite import (  # noqa: E402
    verification_pools, verifications)
from domainwritekit import DSN_ENV, REPO, _issue, _payload


@unittest.skipUnless(
    os.environ.get(DSN_ENV),
    f"{DSN_ENV} is not set — no Postgres server stands for this proof")
class VerificationPoolsPostgresTests(unittest.TestCase):
    """GR #1579 slice 2's specimens: the verification
    pools — the sort a derivation over the standing
    labels (an in-verification issue's pool read
    from the verify: labels it carries, membership
    a relation, no method label standing unsorted),
    outcomes leaving the pools, and the
    triage-mistake record's home (the recording
    act, its refusals, and the calibration read the
    pools are read against). Against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_verify_test2"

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

    # -- standing reads --

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _repo_id(self):
        return self._one(
            "SELECT id FROM repositories WHERE owner = %s"
            " AND name = %s",
            tuple(REPO.split("/", 1)))[0]

    def _seed_issue(self, number=1579, labels=()):
        self.writer.github_webhook(
            "issues", _payload(
                "opened", issue=_issue(number, labels=labels)))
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

    def _pools(self, number):
        rows = verification_pools.pools(self.db, self._repo_id())
        return sorted(r[4] for r in rows if r[2] == number)

    # -- the sort --

    def test_method_labels_sort_into_their_pools(self):
        self._seed_issue(1579, labels=("verify:human",))
        self._seed_issue(1580, labels=("verify:agent",))
        self._seed_issue(1581, labels=("verify:programmatic",))
        self._merge(body="Closes #1579\nCloses #1580\nCloses #1581")
        self.assertEqual(self._pools(1579), ["human"])
        self.assertEqual(self._pools(1580), ["agent"])
        self.assertEqual(self._pools(1581), ["programmatic"])

    def test_two_method_labels_stand_in_both_pools(self):
        self._seed_issue(labels=("verify:human", "verify:agent"))
        self._merge(body="Closes #1579")
        self.assertEqual(self._pools(1579), ["agent", "human"])

    def test_no_method_label_stands_unsorted(self):
        self._seed_issue()
        self._merge(body="Closes #1579")
        self.assertEqual(self._pools(1579), ["unsorted"])

    def test_non_method_labels_do_not_sort(self):
        self._seed_issue(labels=("task:signal", "priority:high"))
        self._merge(body="Closes #1579")
        self.assertEqual(self._pools(1579), ["unsorted"])

    def test_sort_reads_the_labels_as_they_stand(self):
        self._seed_issue()
        self._merge(body="Closes #1579")
        self.assertEqual(self._pools(1579), ["unsorted"])
        self.writer.github_webhook(
            "issues", _payload(
                "labeled",
                issue=_issue(1579, labels=("verify:agent",))))
        self.db.commit()
        self.assertEqual(self._pools(1579), ["agent"])

    def test_pools_read_narrows_by_pool(self):
        self._seed_issue(1579, labels=("verify:human",))
        self._seed_issue(1580, labels=("verify:agent",))
        self._merge(body="Closes #1579\nCloses #1580")
        rows = verification_pools.pools(
            self.db, self._repo_id(), pool="agent")
        self.assertEqual([r[2] for r in rows], [1580])

    # -- outcomes leave the pools --

    def test_passed_and_failed_outcomes_leave_the_pools(self):
        self._seed_issue(1579, labels=("verify:agent",))
        self._seed_issue(1580, labels=("verify:agent",))
        self._merge(body="Closes #1579\nCloses #1580")
        verifications.record_outcome(
            self.db, self._repo_id(), 1579, "passed",
            by="the specimen sweep")
        verifications.record_outcome(
            self.db, self._repo_id(), 1580, "failed",
            by="the specimen sweep")
        self.db.commit()
        self.assertEqual(self._pools(1579), [])
        self.assertEqual(self._pools(1580), [])

    def test_partial_pass_leaves_the_pools_on_its_remainder(self):
        self._seed_issue(labels=("verify:human",))
        self._merge(body="Partial: #1579 — the rest stands staged")
        verifications.record_outcome(
            self.db, self._repo_id(), 1579, "passed",
            by="the specimen sweep")
        self.db.commit()
        self.assertEqual(self._pools(1579), [])

    # -- the triage-mistake record's home --

    def test_mistake_record_stands_and_calibrates(self):
        self._seed_issue(labels=("verify:agent",))
        self._merge(body="Closes #1579")
        row = verification_pools.record_triage_mistake(
            self.db, self._repo_id(), 1579, "wrong-pool",
            pool="agent", by="the desk's hand",
            note="the landing's proof was a human read")
        self.db.commit()
        self.assertEqual(row[2], "wrong-pool")
        self.assertEqual(row[3], "agent")
        self.assertEqual(row[4], "the desk's hand")
        per_pool, by_kind = verification_pools.mistake_standing(
            self.db, self._repo_id())
        self.assertEqual(per_pool, {"agent": 1})
        self.assertEqual(by_kind, {"wrong-pool": 1})

    def test_wrong_pool_record_requires_its_pool(self):
        self._seed_issue()
        with self.assertRaises(ValueError):
            verification_pools.record_triage_mistake(
                self.db, self._repo_id(), 1579, "wrong-pool",
                by="the desk's hand")
        self.db.rollback()

    def test_mistake_record_refuses_bad_kind_and_unowned(self):
        self._seed_issue()
        with self.assertRaises(ValueError):
            verification_pools.record_triage_mistake(
                self.db, self._repo_id(), 1579, "wrong-altitude",
                by="the desk's hand")
        self.db.rollback()
        with self.assertRaises(ValueError):
            verification_pools.record_triage_mistake(
                self.db, self._repo_id(), 1579, "wrong-door",
                by="")
        self.db.rollback()
        self.assertEqual(
            self._one("SELECT count(*) FROM triage_mistakes")[0], 0)

    def test_mistake_on_a_missing_issue_writes_nothing(self):
        self._seed_issue()
        row = verification_pools.record_triage_mistake(
            self.db, self._repo_id(), 9999, "missed-duplicate",
            by="the desk's hand")
        self.db.commit()
        self.assertIsNone(row)
        self.assertEqual(
            self._one("SELECT count(*) FROM triage_mistakes")[0], 0)


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(os.environ[DSN_ENV])
    return urlunsplit(parts._replace(
        path="/gr_verify_test2"))
