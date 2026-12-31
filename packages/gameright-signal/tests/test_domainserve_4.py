from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part3:
    def test_an_unmapped_publication_is_named_and_writes_nothing(self):
        status, answer = self._request("POST", "/events", {
            "type": "worker.screen", "source_key": "t:2",
            "worker": "seat-1", "refs": {"screen": "text"},
        }, self._auth())
        self.assertEqual(status, 202)
        self.assertEqual(answer["writes"], [])
        self.assertEqual(answer["unmapped"], ["worker.screen"])
        count = self.db.execute("SELECT count(*) FROM workers").fetchone()[0]
        self.assertEqual(count, 0)

    def test_the_webhook_writes_through_the_domain_side(self):
        import hashlib
        import hmac as hmac_module

        payload = {
            "action": "opened",
            "issue": {"number": 1769, "title": "Cutover",
                      "state": "open", "labels": [], "milestone": None,
                      "user": {"login": "ViraXVespa"}},
            "repository": {"full_name": "ViraXVespa/GameRight"},
            "sender": {"login": "ViraXVespa"},
        }
        raw = self._json.dumps(payload).encode("utf-8")
        signature = "sha256=" + hmac_module.new(
            b"test-secret", raw, hashlib.sha256).hexdigest()
        status, answer = self._request("POST", "/webhooks/github", None, {})
        self.assertEqual(status, 401)  # no signature, no read
        import urllib.request

        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/webhooks/github", data=raw,
            headers={"X-Hub-Signature-256": signature,
                     "X-GitHub-Event": "issues",
                     "Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=10) as response:
            answer = self._json.loads(response.read().decode("utf-8"))
            self.assertEqual(response.status, 200)
        self.assertTrue(answer["writes"])
        row = self.db.execute(
            "SELECT title FROM issues WHERE number = 1769").fetchone()
        self.assertEqual(row[0], "Cutover")

    def test_trigger_firing_follows_the_receipts_rule(self):
        writer = self.domain._writer
        self.assertEqual(
            writer.trigger_firing("queue-poller", "delivered"),
            ["trigger.stamped"])
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM trigger_fires").fetchone()[0], 0)
        stamp = self.db.execute(
            "SELECT last_success_at FROM triggers"
            " WHERE name = 'queue-poller'").fetchone()[0]
        self.assertIsNotNone(stamp)
        self.assertEqual(
            writer.trigger_firing("queue-poller", "failed", "the read refused"),
            ["trigger.fire_recorded"])
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM trigger_fires").fetchone()[0], 1)
        self.assertEqual(
            writer.trigger_firing("queue-poller", "mystery"),
            ["trigger.fire_recorded"])

    def test_the_feed_refuses_with_the_retirement_named(self):
        status, answer = self._request("GET", "/feed")
        self.assertEqual(status, 410)
        self.assertIn("retired journal layer", answer["error"])

    def test_the_health_answer_carries_the_domain_standing(self):
        # Movement stands first (Step 6e): the health
        # answer's generation is the layer's latest
        # movement moment, and a layer carrying no
        # movement carries none — a worker write is
        # the movement this specimen stands on.
        self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk')")
        self.db.commit()
        status, answer = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(answer["domain"]["tables_standing"], 6)
        self.assertIsNotNone(answer["domain"]["presentation_generation"])
