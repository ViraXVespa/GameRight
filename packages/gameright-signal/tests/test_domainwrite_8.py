from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import unittest
from gameright.signal.githubadapter import AdapterConfig  # noqa: E402
from domainwritekit import REPO, _issue, _payload


class DomainWritePostgres_part7:
    # -- the three chains (GR #2138) --

    def _principal_config(self):
        return AdapterConfig(principal_login="ViraXVespa")

    def _wake_rows(self, kind):
        return self.db.execute(
            "SELECT subject, issue_id, refs FROM wake_entries"
            " WHERE kind = %s ORDER BY id", (kind,)).fetchall()

    def test_principal_comment_lands_its_wake_row(self):
        config = self._principal_config()
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()),
            config=config)
        writes = self.writer.github_webhook(
            "issue_comment",
            self._comment_payload("a plain note, no claim form"),
            config=config)
        self.assertIn("wake.principal-comment", writes)
        rows = self._wake_rows("principal-comment")
        self.assertEqual(len(rows), 1)
        subject, issue_id, refs = rows[0]
        self.assertIn("ViraXVespa", subject)
        self.assertIsNotNone(issue_id)
        self.assertEqual(refs["comment_id"], 4242)
        self.assertEqual(refs["author"], "ViraXVespa")
        # A redelivered creation lands no second row.
        self.writer.github_webhook(
            "issue_comment",
            self._comment_payload("a plain note, no claim form"),
            config=config)
        self.assertEqual(len(self._wake_rows("principal-comment")), 1)

    def test_non_principal_comment_lands_no_wake_row(self):
        config = self._principal_config()
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()),
            config=config)
        writes = self.writer.github_webhook(
            "issue_comment",
            self._comment_payload("a seat's note", author="seat-b"),
            config=config)
        self.assertNotIn("wake.principal-comment", writes)
        self.assertEqual(self._wake_rows("principal-comment"), [])

    def test_principal_comment_fires_the_wake_notice(self):
        import psycopg

        config = self._principal_config()
        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_wake")
            self.writer.github_webhook(
                "issue_comment",
                self._comment_payload("the principal lands"),
                config=config)
            got = [n.payload for n in listener.notifies(timeout=5)]
            self.assertTrue(
                any('"table":"wake_entries"' in p for p in got),
                f"no wake notice among {got}")
        finally:
            listener.close()

    def test_refused_take_leaves_its_record(self):
        self._seed_issue()
        self.writer.github_webhook(
            "issue_comment", self._comment_payload(
                "/claim", author="seat-a"))
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload(
                "/claim", author="seat-b"))
        self.assertIn("claim.take_held_by_another", writes)
        self.assertIn("record.claim-refused", writes)
        rows = self._wake_rows("claim-refused")
        self.assertEqual(len(rows), 1)
        _, _, refs = rows[0]
        self.assertEqual(refs["holder"], "seat-b")
        self.assertEqual(refs["standing_holder"], "seat-a")
        self.assertEqual(refs["judgment"], "take-held-by-another")
        # The first live hold stands.
        holder = self._one(
            "SELECT w.name FROM issues i"
            " JOIN workers w ON w.id = i.claimed_by"
            " WHERE i.number = 1765")
        self.assertEqual(holder[0], "seat-a")

    def test_refused_take_fires_no_wake_notice(self):
        import psycopg

        self._seed_issue()
        self.writer.github_webhook(
            "issue_comment", self._comment_payload(
                "/claim", author="seat-a"))
        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_wake")
            self.writer.github_webhook(
                "issue_comment", self._comment_payload(
                    "/claim", author="seat-b"))
            got = [n.payload for n in listener.notifies(timeout=2)]
            self.assertFalse(
                any('"table":"wake_entries"' in p for p in got),
                f"a wake notice fired on the record: {got}")
        finally:
            listener.close()
        # The record itself stands, as a record.
        self.assertEqual(len(self._wake_rows("claim-refused")), 1)

    def test_refused_release_leaves_its_record(self):
        self._seed_issue()
        self.writer.github_webhook(
            "issue_comment", self._comment_payload(
                "/claim", author="seat-a"))
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload(
                "/release", author="seat-b"))
        self.assertIn("claim.release_not_holder", writes)
        rows = self._wake_rows("claim-refused")
        self.assertEqual(len(rows), 1)
        _, _, refs = rows[0]
        self.assertEqual(refs["holder"], "seat-b")
        self.assertEqual(refs["standing_holder"], "seat-a")
        self.assertEqual(refs["judgment"], "release-not-holder")
        # A successful release writes no refusal row.
        self.writer.github_webhook(
            "issue_comment", self._comment_payload(
                "/release", author="seat-a"))
        self.assertEqual(len(self._wake_rows("claim-refused")), 1)

    def _push_payload(self, **kw):
        payload = {
            "ref": "refs/heads/seat/2138-chains",
            "before": "a" * 40, "after": "b" * 40,
            "forced": False,
            "commits": [{"id": "b" * 40}],
            "pusher": {"name": "ViraXVespa"},
            "sender": {"login": "ViraXVespa"},
            "repository": {"full_name": REPO,
                           "default_branch": "main"},
        }
        payload.update(kw)
        return payload

    def test_push_writes_its_own_row(self):
        writes = self.writer.github_webhook(
            "push", self._push_payload())
        self.assertEqual(writes, ["push.recorded"])
        row = self._one(
            "SELECT ref, before_sha, after_sha, pusher,"
            " commit_count, forced FROM pushes")
        self.assertEqual(
            row, ("refs/heads/seat/2138-chains", "a" * 40,
                  "b" * 40, "ViraXVespa", 1, False))
        # A redelivered push stands as one row.
        self.writer.github_webhook("push", self._push_payload())
        self.assertEqual(self._count("pushes"), 1)

    def test_push_row_stands_beside_the_documents_leg(self):
        payload = self._push_payload(
            ref="refs/heads/main",
            commits=[{"id": "b" * 40, "added": [], "removed": [],
                      "modified": ["design/routes.yaml"]}],
            documents={"design/routes.yaml":
                       {"body": "doors: []\n", "sha": "c" * 40}})
        writes = self.writer.github_webhook("push", payload)
        self.assertIn("push.recorded", writes)
        self.assertIn("document.upsert", writes)
        self.assertEqual(self._count("pushes"), 1)
        self.assertEqual(self._count("repo_documents"), 1)

    def test_refused_push_rolls_its_row_back(self):
        payload = self._push_payload(
            ref="refs/heads/main",
            commits=[{"id": "b" * 40, "added": [], "removed": [],
                      "modified": ["design/routes.yaml"]}])
        with self.assertRaises(ValueError):
            self.writer.github_webhook("push", payload)
        self.db.rollback()
        self.assertEqual(self._count("pushes"), 0)


if __name__ == "__main__":
    unittest.main()
