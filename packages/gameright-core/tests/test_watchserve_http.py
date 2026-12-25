from watchservekit import *  # noqa: F401,F403
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from gameright.core import definitions, watch, watchserve, watchverdict
from watchservekit import FIXTURES, SECRET, sign


class HttpRoundTripTests(unittest.TestCase):
    def test_signed_sequence_lands_one_event_in_the_sink(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "watch.json"
            sink_path = Path(tmp) / "events.jsonl"
            state = watchverdict.new_state()
            watchverdict.register(state, "example/repo", 7, "test-desk",
                                  branch="feature")
            service = watchserve._Service(state_path, sink_path, SECRET, state)
            server = watchserve.build_server(service, "127.0.0.1", 0)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{port}"
                health = urllib.request.urlopen(base + "/health", timeout=5)
                self.assertEqual(health.status, 200)
                deliveries = json.loads((FIXTURES / "green.json").read_text())["events"]
                for delivery in deliveries:
                    body = json.dumps(delivery["payload"]).encode()
                    request = urllib.request.Request(
                        base + "/webhook", data=body, method="POST",
                        headers={"X-GitHub-Event": delivery["type"],
                                 "X-Hub-Signature-256": sign(body),
                                 "Content-Type": "application/json"})
                    with urllib.request.urlopen(request, timeout=5) as response:
                        self.assertEqual(response.status, 200)
                bad = urllib.request.Request(
                    base + "/webhook", data=b"{}", method="POST",
                    headers={"X-GitHub-Event": "check_run",
                             "X-Hub-Signature-256": "sha256=" + "0" * 64})
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    urllib.request.urlopen(bad, timeout=5)
                self.assertEqual(caught.exception.code, 401)
            finally:
                server.shutdown()
                server.server_close()
            lines = sink_path.read_text().strip().splitlines()
            self.assertEqual(len(lines), 1)
            event = json.loads(lines[0])
            self.assertEqual(event["verdict"], "green")
            self.assertEqual(event["destination"], "test-desk")


if __name__ == "__main__":
    unittest.main()
