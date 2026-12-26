from __future__ import annotations
from movementsuitekit import *  # noqa: F401,F403
from suitekit import OBSERVED_BUDGET, R, R2, REPORTED_BUDGET, T0, World, check_bar
from movementsuitekit import world_journal


class MovementSuite_part4:
    def test_item10_concurrent_ingress(self):
        import threading
        from http.server import ThreadingHTTPServer

        from gameright.signal.tokens import TokenStore
        from gameright.signal.publish import make_handler, publish_event

        tokens = TokenStore(self.tmp_path / "tokens.json")
        token_a = tokens.issue("ingress-a")
        token_b = tokens.issue("ingress-b")
        journal = world_journal(self.tmp_path)
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(journal, tokens, "secret"))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"
        per_agent = 40
        shared = 5
        errors: list = []

        def publish(token: str, tag: str):
            try:
                for i in range(per_agent):
                    publish_event(base, token, {
                        "type": "worker.started", "occurred_at": T0 + i, "provenance": "reported",
                        "source_key": f"{tag}:{i}", "source_hash": "",
                        "repo": R, "refs": {}, "summary": f"{tag} event {i}",
                    })
                for i in range(shared):
                    publish_event(base, token, {
                        "type": "pr.merged", "occurred_at": T0 + i, "provenance": "reported",
                        "source_key": f"shared:{i}", "source_hash": "",
                        "repo": R, "refs": {"pr": 900 + i, "closing_refs": []},
                        "summary": f"shared event {i}",
                    })
            except Exception as exc:  # pragma: no cover - failure surface
                errors.append(exc)

        threads = [threading.Thread(target=publish, args=(token_a, "a")),
                   threading.Thread(target=publish, args=(token_b, "b"))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        server.shutdown()

        assert not errors
        # 80 distinct + 5 shared (each published twice, journaled once).
        assert journal.count() == 2 * per_agent + shared
        assert journal.verify().ok
        seqs = [seq for seq, _ev in journal.read().events]
        assert seqs == list(range(1, journal.count() + 1))
        journal.close()
