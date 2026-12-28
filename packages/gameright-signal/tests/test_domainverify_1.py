from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402
from gameright.signal.domainwrite import verifications  # noqa: E402
from domainwritekit import DSN_ENV, REPO, _issue, _payload


@unittest.skipUnless(
    os.environ.get(DSN_ENV),
    f"{DSN_ENV} is not set — no Postgres server stands for this proof")
class VerificationStatePostgresTests(unittest.TestCase):
    """GR #1579 slice 1's specimens: the verification
    state — a merged pull request moves its named
    issues into verification (one entry per landing,
    partial where the record declares it), closure
    is an outcome recorded by a deliberate act, the
    standings derive from the newest entry, and the
    closed-without-verification condition pictures a
    closure carrying no outcome. Against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_verify_test1"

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

    def _seed_issue(self, number=1579, state="open"):
        self.writer.github_webhook(
            "issues", _payload(
                "opened" if state == "open" else "closed",
                issue=_issue(number, state=state)))
        self.db.commit()

    def _pr(self, number=2400, merged=True, body="",
            state="closed"):
        return {
            "number": number, "title": "the landing PR",
            "state": state, "merged": merged,
            "merged_at": "2026-12-22T10:00:00Z" if merged else None,
            "merge_commit_sha": "def5678" if merged else None,
            "head": {"sha": "abc1234"}, "draft": False,
            "body": body,
            "html_url": f"https://github.com/{REPO}/pull/{number}",
            "created_at": "2026-12-22T08:00:00Z",
            "updated_at": "2026-12-22T08:05:00Z",
        }

    def _merge(self, number=2400, body=""):
        writes = self.writer.github_webhook(
            "pull_request",
            _payload("closed",
                     pull_request=self._pr(number, body=body)))
        self.db.commit()
        return writes

    def _standing(self, number=1579):
        rows = verifications.standings(self.db, self._repo_id(), number)
        return rows[0] if rows else None

    def _condition(self, number=1579):
        return self._one(
            "SELECT condition, ground FROM standing_conditions"
            " WHERE condition = 'closed-without-verification'"
            " AND key = %s",
            (f"{REPO}#{number}",))

    # -- the entry --

    def test_merged_pr_moves_issue_into_verification(self):
        self._seed_issue()
        writes = self._merge(body="Closes #1579")
        self.assertIn("verification.enter", writes)
        row = self._one(
            "SELECT partial, remainder, merge_sha, outcome"
            " FROM issue_verifications")
        self.assertEqual(row, (False, None, "def5678", None))
        standing = self._standing()
        self.assertEqual(standing[11], "in-verification")

    def test_partial_line_carries_the_remainder(self):
        self._seed_issue()
        self._merge(body=(
            "Refs #1579\n"
            "Partial: #1579 — the successor feed remains"
            " staged behind the pool"))
        row = self._one(
            "SELECT partial, remainder"
            " FROM issue_verifications")
        self.assertEqual(
            row, (True, "the successor feed remains"
                        " staged behind the pool"))

    def test_unmerged_close_and_open_write_no_entry(self):
        self._seed_issue()
        self.writer.github_webhook(
            "pull_request",
            _payload("closed", pull_request=self._pr(
                2401, merged=False, body="Closes #1579")))
        self.db.commit()
        self.assertEqual(
            self._one("SELECT count(*) FROM"
                      " issue_verifications")[0], 0)

    def test_redelivered_merge_writes_no_second_entry(self):
        self._seed_issue()
        self._merge(body="Closes #1579")
        self._merge(body="Closes #1579")
        self.assertEqual(
            self._one("SELECT count(*) FROM"
                      " issue_verifications")[0], 1)

    def test_named_card_without_issue_row_is_missed_not_written(self):
        self._seed_issue()
        pr_id = self._merge_pr_row()
        entries, missed = verifications.enter_from_merge(
            self.db, self._repo_id(), pr_id,
            "Closes #1579\nCloses #9999")
        self.db.commit()
        self.assertEqual(missed, [9999])
        self.assertEqual(len(entries), 1)

    def _merge_pr_row(self):
        self._merge(body="Closes #1579")
        return self._one(
            "SELECT id FROM pull_requests WHERE number = 2400")[0]

    # -- the outcome --

    def test_passed_outcome_on_full_entry_verifies(self):
        self._seed_issue()
        self._merge(body="Closes #1579")
        row = verifications.record_outcome(
            self.db, self._repo_id(), 1579, "passed",
            by="the specimen sweep")
        self.db.commit()
        self.assertEqual(row[7], "passed")
        self.assertEqual(row[9], "the specimen sweep")
        self.assertEqual(self._standing()[11], "verified")

    def test_passed_outcome_on_partial_entry_stands_on_remainder(self):
        self._seed_issue()
        self._merge(body=(
            "Partial: #1579 — the rest stands staged"))
        verifications.record_outcome(
            self.db, self._repo_id(), 1579, "passed",
            by="the specimen sweep")
        self.db.commit()
        standing = self._standing()
        self.assertEqual(standing[11], "partially-verified")
        self.assertEqual(standing[6], "the rest stands staged")

    def test_failed_outcome_returns_the_issue(self):
        self._seed_issue()
        self._merge(body="Closes #1579")
        verifications.record_outcome(
            self.db, self._repo_id(), 1579, "failed",
            by="the specimen sweep",
            note="the landing's third feed never stood")
        self.db.commit()
        self.assertEqual(self._standing()[11], "returned")

    def test_second_outcome_refuses(self):
        self._seed_issue()
        self._merge(body="Closes #1579")
        verifications.record_outcome(
            self.db, self._repo_id(), 1579, "passed",
            by="the specimen sweep")
        again = verifications.record_outcome(
            self.db, self._repo_id(), 1579, "failed",
            by="the specimen sweep")
        self.db.commit()
        self.assertIsNone(again)
        self.assertEqual(self._standing()[11], "verified")

    # -- the detector --

    def _close_issue_at(self, number, when):
        self.db.execute(
            "UPDATE issues SET state = 'closed',"
            " closed_at = %s WHERE number = %s",
            (when, number))
        self.db.commit()

    def test_close_without_entry_pictures_after_the_epoch(self):
        self._seed_issue()
        self._seed_issue(1600)
        # The state's first entry stands (the epoch).
        self._merge(body="Closes #1579")
        self._close_issue_at(1600, "2999-01-01T00:00:00Z")
        found = self._condition(1600)
        self.assertIsNotNone(found)
        self.assertIn("no verification entry", found[1])

    def test_close_before_the_epoch_does_not_picture(self):
        self._seed_issue(1600)
        self._close_issue_at(1600, "2000-01-01T00:00:00Z")
        self._seed_issue()
        self._merge(body="Closes #1579")
        self.assertIsNone(self._condition(1600))

    def test_close_ahead_of_outcome_pictures_until_the_outcome(self):
        self._seed_issue()
        self._merge(body="Closes #1579")
        self._close_issue_at(1579, "2999-01-01T00:00:00Z")
        found = self._condition(1579)
        self.assertIsNotNone(found)
        self.assertIn("ahead of its verification", found[1])
        verifications.record_outcome(
            self.db, self._repo_id(), 1579, "passed",
            by="the specimen sweep")
        self.db.commit()
        self.assertIsNone(self._condition(1579))

    def test_closed_partial_pass_still_pictures_the_remainder(self):
        self._seed_issue()
        self._merge(body=(
            "Partial: #1579 — the rest stands staged"))
        verifications.record_outcome(
            self.db, self._repo_id(), 1579, "passed",
            by="the specimen sweep")
        self.db.commit()
        self._close_issue_at(1579, "2999-01-01T00:00:00Z")
        found = self._condition(1579)
        self.assertIsNotNone(found)
        self.assertIn("the rest stands staged", found[1])


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(os.environ[DSN_ENV])
    return urlunsplit(parts._replace(
        path="/gr_verify_test1"))
