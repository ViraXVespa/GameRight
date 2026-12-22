"""The claims read, composed and served (GR #1691's
composition, re-homed GR #1729): the serve's /claims
route — the journal's standing claims answered from the
claim derivation in one response, with the span the
composition states.

The specimens run over HTTP against the real handler
bound to a real journal, in the deliveries route
suite's form: the answer is the derivation's rows (a
worker's start stands its claim, its finish releases
it — nothing is folded from the log at read time), the
span names the seq the derivation stands through and
how many claims stand (so a short read names itself
against it), there is no scan and no window, and the
route is token-gated like the tail.
"""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

T0 = 1_000_000.0
SECRET = "hook-secret"


def worker_event(source_key: str, kind: str, occurred_at: float,
                 issue: int, agent: str):
    return make_event(
        kind,
        occurred_at=occurred_at,
        observed_at=occurred_at,
        provenance="reported",
        source_key=source_key,
        source_record={},
        ingress="test",
        repo="GameRight",
        worker=agent,
        sub_contact="GameRight",
        refs={"issue_ref": f"GameRight#{issue}"} if issue else {},
        summary=f"event {source_key}",
    )


class ClaimsRouteTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        tmp = Path(self._tmpdir.name)
        self.journal = SqliteJournal(tmp / "journal.db")
        tokens = TokenStore(tmp / "tokens.json")
        self.token = tokens.issue("reader")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, SECRET),
        )
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def _call(self, path: str, auth: bool = True):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", method="GET")
        if auth:
            req.add_header("Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read() or b"{}")

    def test_the_answer_is_the_derivations_standing_claims(self):
        self.journal.append(worker_event(
            "e:1", "worker.started", T0, 1500, "gr-a"))
        self.journal.append(worker_event(
            "e:2", "worker.started", T0 + 1, 1680, "gr-b"))
        self.journal.append(worker_event(
            "e:3", "worker.activity", T0 + 2, 0, "gr-a"))
        self.journal.append(worker_event(
            "e:4", "worker.finished", T0 + 3, 1500, "gr-a"))
        status, payload = self._call("/claims")
        self.assertEqual(status, 200)
        # gr-a's claim fell with its finish; gr-b's stands.
        # The row is the projection's own shape.
        self.assertEqual(len(payload["claims"]), 1)
        row = payload["claims"][0]
        self.assertEqual(row["repo"], "GameRight")
        self.assertEqual(row["number"], 1680)
        self.assertEqual(row["worker"], "gr-b")
        self.assertEqual(row["taken_seq"], 2)
        # The span states the whole composition: the seq
        # the derivation stands through, and how many
        # claims stand.
        self.assertEqual(payload["span"], {
            "derived_through": 4, "standing_claims": 1,
        })
        self.assertEqual(payload["latest"], 4)

    def test_there_is_no_window(self):
        self.journal.append(worker_event(
            "e:1", "worker.started", T0, 1500, "gr-a"))
        self.journal.append(worker_event(
            "e:2", "worker.started", T0 + 1, 1680, "gr-b"))
        # A scan parameter from the windowed form's day
        # bounds nothing: the derivation is whole by
        # construction, so both claims stand in the
        # answer whatever the ask carries.
        status, payload = self._call("/claims?scan=1")
        self.assertEqual(status, 200)
        self.assertEqual(payload["span"]["standing_claims"], 2)
        self.assertEqual(len(payload["claims"]), 2)

    def test_the_route_is_token_gated_like_the_tail(self):
        self.journal.append(worker_event(
            "e:1", "worker.started", T0, 1500, "gr-a"))
        status, _payload = self._call("/claims", auth=False)
        self.assertEqual(status, 401)


if __name__ == "__main__":
    unittest.main()
