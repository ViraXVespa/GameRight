from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403
import unittest
from gameright.signal.githubadapter import AdapterConfig  # noqa: E402
from domainwritekit import REPO, _issue, _payload


class DomainWritePostgres_part6:
    def test_notices_fire_with_key_payloads(self):
        import psycopg

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_domain")
            listener.execute("LISTEN gameright_claims")
            self._seed_issue()
            self.writer.github_webhook(
                "issue_comment", self._comment_payload("/claim",
                                                       author="seat-b"))
            got = {}
            for notice in listener.notifies(timeout=5):
                got.setdefault(notice.channel, []).append(notice.payload)
            self.assertIn("gameright_domain", got)
            self.assertIn("gameright_claims", got)
            claim = got["gameright_claims"][0]
            self.assertIn('"action":"taken"', claim)
            self.assertIn('"worker":"seat-b"', claim)
            domain = " ".join(got["gameright_domain"])
            self.assertIn('"table":"issues"', domain)
            self.assertIn(f'"key":"{REPO}#1765"', domain)
        finally:
            listener.close()

    def test_no_holder_claim_fires_no_claim_notice(self):
        import psycopg

        config = AdapterConfig(claim_boards={REPO: "label"})
        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_claims")
            self.writer.github_webhook(
                "issues", _payload("opened", issue=_issue()), config=config)
            self.writer.github_webhook(
                "issues",
                _payload("labeled", issue=_issue(labels=("claimed",)),
                         label={"name": "claimed"}),
                config=config)
            got = list(listener.notifies(timeout=1))
            self.assertEqual(got, [])
        finally:
            listener.close()


if __name__ == "__main__":
    unittest.main()
