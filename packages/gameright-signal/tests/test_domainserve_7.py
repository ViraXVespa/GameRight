from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part4:
    def test_the_state_survives_a_serve_restart_whole(self):
        # GR #2142: the prepared document stands in the
        # layer, not the process. A worker lands and the
        # standing refresher composes it; the serve then
        # restarts — a fresh serve over the same layer,
        # its own refresher not yet cycled — and /state
        # answers the last composition whole, its record
        # naming the generation that prepared it. A
        # restart opens no empty window.
        import threading
        from http.server import ThreadingHTTPServer

        import psycopg

        from gameright.signal import domainread
        from gameright.signal.githubadapter import AdapterConfig
        from surfaceauthkit import registry

        conn = psycopg.connect(self.dsn)
        refresher = domainread.PresentationRefresher(conn)
        refresher.listen()
        self.addCleanup(conn.close)
        status, answer = self._request("POST", "/events", {
            "type": "worker.started", "source_key": "t:restart",
            "worker": "seat-restart", "sub_contact": "GameRight",
            "occurred_at": 1_700_000_000.0,
            "refs": {"parent": "GameRight",
                     "issue_ref": "GameRight#2142"},
            "door": "signal.system", "label": "GameRight#2142",
        }, self._auth())
        self.assertEqual(status, 202)
        record = None
        for _ in range(50):
            refresher.poll(timeout=0.2)
            record = refresher.refresh_pending()
            if record is not None:
                break
        self.assertIsNotNone(record)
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

    def test_state_declares_not_ready_when_no_composition_stands(self):
        # GR #2142: a layer on which no composition has
        # landed — the refresh record stands empty —
        # declares not-ready by name on /state, and
        # /health states the unreadiness beside its
        # standing. Neither answer is an empty document.
        self.db.execute("DELETE FROM presentation_refreshes")
        self.db.commit()
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 503)
        self.assertIn("does not stand yet", answer["error"])
        status, answer = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertFalse(answer["domain"]["presentation_ready"])
        self.assertIsNone(answer["domain"]["presentation_generation"])

    def test_state_declares_not_ready_when_the_layer_does_not_answer(self):
        # GR #2142: the prepared state dropped under
        # the serve (the read layer's re-application
        # window) is a named 503, not a dropped
        # connection — the consumer can tell the layer
        # is down from the answer itself. The sibling
        # read routes carry the same form: /claims
        # against its dropped source view answers
        # named too.
        self.db.execute("DROP MATERIALIZED VIEW presentation_state")
        # A binding's source drops with it (GR #2776):
        # the workers panel is the scene binding's
        # source and the composition's besides, and
        # the re-application window takes the read
        # layer's objects whole — the cascade carries
        # the views standing on the panel.
        self.db.execute(
            "DROP MATERIALIZED VIEW presentation_workers CASCADE")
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

    def test_health_states_ready_when_a_composition_stands(self):
        # GR #2142: the standing setUp leaves the read
        # layer's build record standing — a composition
        # stands — and /health says so.
        status, answer = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertTrue(answer["domain"]["presentation_ready"])
        self.assertIsNotNone(answer["domain"]["presentation_generation"])
