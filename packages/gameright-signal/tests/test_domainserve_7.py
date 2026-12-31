from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part4:
    def test_the_state_survives_a_serve_restart_whole(self):
        # GR #2142, in Step 6e's form: the state stands
        # in the layer's views, not the process. A
        # worker lands; the serve then restarts — a
        # fresh serve over the same layer — and /state
        # answers the standing state whole, its
        # generation the movement moment both serves
        # read. A restart opens no empty window: no
        # composition stands in either process to lose.
        import threading
        from http.server import ThreadingHTTPServer

        from gameright.signal.githubadapter import AdapterConfig
        from surfaceauthkit import registry

        status, answer = self._request("POST", "/events", {
            "type": "worker.started", "source_key": "t:restart",
            "worker": "seat-restart", "sub_contact": "GameRight",
            "occurred_at": 1_700_000_000.0,
            "refs": {"parent": "GameRight",
                     "issue_ref": "GameRight#2142"},
            "door": "signal.system", "label": "GameRight#2142",
        }, self._auth())
        self.assertEqual(status, 202)
        status, before = self._request(
            "GET", "/state", headers=self._auth())
        self.assertEqual(status, 200)
        self.assertEqual(
            [w["name"] for w in before["state"]["workers"]],
            ["GameRight", "seat-restart"])

        # The restart: a fresh serve over the same
        # layer, nothing in the first serve carried
        # over but the database itself.
        import tempfile

        domain2 = publish.DomainServe(self.dsn)
        tmp2 = tempfile.TemporaryDirectory()
        self.addCleanup(tmp2.cleanup)
        self.addCleanup(domain2.close)
        tokens2, signed2 = registry(tmp2.name)
        handler2 = publish.make_domain_handler(
            domain2, tokens2, "test-secret", AdapterConfig())
        server2 = ThreadingHTTPServer(("127.0.0.1", 0), handler2)
        self.addCleanup(server2.server_close)
        self.addCleanup(server2.shutdown)
        thread2 = threading.Thread(target=server2.serve_forever,
                                   daemon=True)
        thread2.start()
        port2 = server2.server_address[1]
        import json
        import urllib.request

        request = urllib.request.Request(
            f"http://127.0.0.1:{port2}/state", method="GET",
            headers=signed2["muse"])
        with urllib.request.urlopen(request, timeout=10) as response:
            self.assertEqual(response.status, 200)
            after = json.loads(response.read().decode("utf-8"))
        self.assertEqual(
            [w["name"] for w in after["state"]["workers"]],
            ["GameRight", "seat-restart"])
        self.assertEqual(after["presentation"]["generation"],
                         before["presentation"]["generation"])

    def test_state_declares_not_ready_when_no_movement_stands(self):
        # GR #2142, in Step 6e's form: a layer on which
        # no movement has landed — no worker, issue,
        # pull request, work record or wake entry
        # stands — declares not-ready by name on
        # /state, and /health states the unreadiness
        # beside its standing. Neither answer is an
        # empty document. The setUp's layer carries
        # marks and schema, neither of which is
        # movement the generation reads.
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 503)
        self.assertIn("carries no movement yet", answer["error"])
        status, answer = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertFalse(answer["domain"]["presentation_ready"])
        self.assertIsNone(answer["domain"]["presentation_generation"])

    def test_state_declares_not_ready_when_the_layer_does_not_answer(self):
        # GR #2142: a binding's source dropped under
        # the serve (the read layer's re-application
        # window) is a named 503, not a dropped
        # connection — the consumer can tell the layer
        # is down from the answer itself. The sibling
        # read routes carry the same form: /claims
        # against its dropped source view answers
        # named too.
        # The scene binding's source drops (Step 6e):
        # the cascade carries the views standing on
        # it, and the state read's binding fails.
        self.db.execute(
            "DROP VIEW standing_scene_workers CASCADE")
        self.db.commit()
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 503)
        self.assertIn("does not answer", answer["error"])
        self.db.execute("DROP VIEW standing_issues CASCADE")
        self.db.commit()
        status, answer = self._request("GET", "/claims",
                                       headers=self._auth())
        self.assertEqual(status, 503)
        self.assertIn("does not answer", answer["error"])

    def test_health_states_ready_when_movement_stands(self):
        # GR #2142, in Step 6e's form: movement stands
        # on the layer — a worker write — and /health
        # says so: the generation is the movement
        # moment, and readiness is its standing.
        self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk')")
        self.db.commit()
        status, answer = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertTrue(answer["domain"]["presentation_ready"])
        self.assertIsNotNone(answer["domain"]["presentation_generation"])
