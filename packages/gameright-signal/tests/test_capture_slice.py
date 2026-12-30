"""The capture engine's captured document (GR #2894).

The photographed page reads the layer's standing from
its state route: the engine fetches that document and
fulfils the page's state-route asks from it, whole,
whatever the ask's query — the page's lives read the
document by its shape, as they read the serve's. No
browser, no live serve.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.captureshoot import (  # noqa: E402
    answer_captured_state,
    state_request,
)

STATE = "https://serve.example/state"


def _document() -> bytes:
    return json.dumps({
        "envelope": "signaling-state/1",
        "served_at": 100,
        "state": {"workers": [], "issues": []},
        "presentation": {"generation": 7},
    }).encode()


class CaptureStateTests(unittest.TestCase):
    def test_the_bare_url_is_the_state_route(self):
        self.assertTrue(state_request(STATE, STATE))

    def test_a_query_url_is_the_state_route(self):
        self.assertTrue(state_request(
            STATE + "?initial=1", STATE))
        self.assertTrue(state_request(
            STATE + "?from_seq=8&wait=20", STATE))

    def test_the_feed_and_wake_routes_are_not_the_state_route(self):
        self.assertFalse(state_request(
            STATE.replace("/state", "/feed"), STATE))
        self.assertFalse(state_request(
            STATE.replace("/state", "/wake"), STATE))

    def test_the_document_answers_whole_at_any_ask(self):
        for url in (STATE, STATE + "?initial=1",
                    STATE + "?from_seq=8&wait=20"):
            answered = answer_captured_state(
                _document(), url, STATE)
            self.assertEqual(
                json.loads(answered), json.loads(_document()))

    def test_another_route_is_not_answered(self):
        self.assertIsNone(answer_captured_state(
            _document(), STATE.replace("/state", "/feed"),
            STATE))
        self.assertIsNone(answer_captured_state(
            _document(), STATE.replace("/state", "/wake"),
            STATE))


if __name__ == "__main__":
    unittest.main()
