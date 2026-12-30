from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part20:
    """The wake set read in its own form (GR #2928,
    statement 73): one desk's wake entries asked for
    as a query — the consumer's open rows past the
    reader's cursor, in the wake form's fields — and
    no other desk's rows, no disposed row, and no
    other member of the standing state on the path."""

    def _owner(self):
        return self.db.execute(
            "SELECT owner FROM repositories"
            " GROUP BY owner ORDER BY count(*) DESC LIMIT 1"
        ).fetchone()[0]

    def _wake(self, kind, subject, pr_number=None,
              disposition=None):
        pr = self._pull_request(pr_number) if pr_number else None
        row = self.db.execute(
            "INSERT INTO wake_entries (kind, subject,"
            " pull_request_id, refs, disposition,"
            " disposed_at) VALUES (%s, %s, %s,"
            " '{}'::jsonb, %s,"
            " CASE WHEN %s::text IS NULL THEN NULL"
            " ELSE now() END) RETURNING id",
            (kind, subject, pr, disposition, disposition),
        ).fetchone()
        self.db.commit()
        return row[0]

    def test_the_wake_set_read_answers_one_desks_open_rows(self):
        # The kind-only routes state the consumers
        # these specimens read against: an outside
        # opening routes to the Author's surface (the
        # repositories' owner), a retired class to
        # `record` (wake_route_kinds, GR #2468).
        owner = self._owner()
        first = self._wake(
            "outside-pr", "a PR opened from outside", 9201)
        second = self._wake(
            "outside-pr", "a second outside opening", 9202)
        self._wake("claim-refused", "a retired class row", 9203)
        self._wake(
            "outside-pr", "an already-disposed opening",
            9204, disposition="acted")

        rows = domainread.read_wake_entries(self.db, owner)
        self.assertEqual(
            [r["id"] for r in rows], [first, second])
        self.assertEqual(
            {r["subject"] for r in rows},
            {"a PR opened from outside",
             "a second outside opening"})
        for row in rows:
            self.assertEqual(
                set(row),
                {"id", "kind", "subject", "issue_ref",
                 "pull_request_ref", "worker_name", "refs",
                 "entered_at"})

        record_rows = domainread.read_wake_entries(
            self.db, "record")
        self.assertEqual(len(record_rows), 1)
        self.assertEqual(
            record_rows[0]["subject"], "a retired class row")

    def test_the_wake_set_read_honours_the_cursor(self):
        owner = self._owner()
        first = self._wake(
            "outside-pr", "the carried opening", 9211)
        second = self._wake(
            "outside-pr", "the standing opening", 9212)
        rows = domainread.read_wake_entries(
            self.db, owner, after_id=first)
        self.assertEqual([r["id"] for r in rows], [second])
        self.assertEqual(
            domainread.read_wake_entries(
                self.db, owner, after_id=second),
            [])
        self.assertEqual(
            domainread.read_wake_entries(
                self.db, "no such desk"),
            [])
