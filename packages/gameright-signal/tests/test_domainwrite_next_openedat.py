from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
from domainwritekit import REPO, _payload


class DomainWritePostgres_part10:
    """GR #2583: a standing PR record carries its
    opened_at from its first ingestion. The fold
    refuses a record silent on its opening, before
    any write; the check write's bare ensure row —
    the one first-write form whose delivery carries
    no opening moment — is filled by the PR delivery
    that lands after it."""

    def test_a_record_without_created_at_is_refused(self):
        pr = self._pr()
        del pr["created_at"]
        with self.assertRaises(ValueError) as caught:
            self.writer.github_webhook(
                "pull_request", _payload("opened", pull_request=pr))
        self.assertIn("no created_at", str(caught.exception))
        self.assertIn("2583", str(caught.exception))
        # The refusal stands before any write: no row,
        # and the delivery's transaction carries none.
        self.assertEqual(self._count("pull_requests"), 0)

    def test_the_upsert_carries_opened_at_from_the_record(self):
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        self.assertEqual(
            self._one("SELECT opened_at::text FROM pull_requests"
                      " WHERE number = 1771"),
            ("2026-12-22 08:00:00+00",))

    def test_the_check_ensure_row_is_filled_by_the_pr_delivery(self):
        # The check write lands first, as it does in
        # the ordinary race: its ensure stands a bare
        # row, carrying no opened_at — the delivery
        # carries no opening moment to land.
        run = {"name": "prove", "status": "completed",
               "conclusion": "success", "head_sha": "abc1234",
               "started_at": "2026-12-22T08:10:00Z",
               "completed_at": "2026-12-22T08:20:00Z",
               "pull_requests": [{"number": 1771,
                                  "head": {"sha": "abc1234"}}]}
        self.writer.github_webhook(
            "check_run", _payload("completed", check_run=run))
        self.assertEqual(
            self._one("SELECT opened_at FROM pull_requests"
                      " WHERE number = 1771"),
            (None,))
        # The PR delivery lands: the fold fills the
        # moment in, on the standing row, and the
        # check fact the ensure carried stands.
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        row = self._one(
            "SELECT opened_at::text, checks FROM pull_requests"
            " WHERE number = 1771")
        self.assertEqual(row[0], "2026-12-22 08:00:00+00")
        self.assertEqual(sorted(row[1]), ["prove"])
        self.assertEqual(self._count("pull_requests"), 1)
