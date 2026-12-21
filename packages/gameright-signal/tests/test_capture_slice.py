"""The capture engine's staged feed (GR #1278).

The photographed page asks for a newest slice, a backfill
below a seq, and a delta after a cursor. Those forms are
answered from the feed the engine already fetched. No
browser, no live journal, and no wait.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.captureshoot import (  # noqa: E402
    answer_captured_feed,
    feed_request,
    slice_captured_feed,
)

JOURNAL = "https://journal.example/feed"


def _feed() -> bytes:
    events = [
        {"seq": 1, "type": "a", "occurred_at": 10},
        {"seq": 2, "type": "b", "occurred_at": 20},
        {"seq": 4, "type": "c", "occurred_at": 30},
        {"seq": 7, "type": "d", "occurred_at": 40},
        {"seq": 8, "type": "e", "occurred_at": 50},
    ]
    return json.dumps({
        "envelope": "signaling-journal/1",
        "served_at": 100,
        "latest": 8,
        "events": events,
    }).encode()


def _seqs(body: bytes) -> list[int]:
    return [event["seq"] for event in json.loads(body)["events"]]


class CaptureSliceTests(unittest.TestCase):
    def test_the_bare_url_is_the_captured_feed(self):
        body = slice_captured_feed(_feed(), {})
        self.assertEqual(_seqs(body), [1, 2, 4, 7, 8])
        self.assertEqual(json.loads(body)["latest"], 8)

    def test_limit_is_the_newest_slice(self):
        body = slice_captured_feed(_feed(), {"limit": ["2"]})
        self.assertEqual(_seqs(body), [7, 8])
        self.assertEqual(json.loads(body)["latest"], 8)

    def test_before_seq_is_the_backfill(self):
        body = slice_captured_feed(
            _feed(), {"before_seq": ["7"], "limit": ["2"]})
        self.assertEqual(_seqs(body), [2, 4])

    def test_from_seq_is_the_delta_and_wait_does_not_change_it(self):
        query = {"from_seq": ["4"], "wait": ["20"]}
        body = slice_captured_feed(_feed(), query)
        self.assertEqual(_seqs(body), [7, 8])
        self.assertEqual(json.loads(body)["latest"], 8)

    def test_a_cursor_at_the_head_is_empty_at_once(self):
        body = slice_captured_feed(
            _feed(), {"from_seq": ["8"], "wait": ["30"]})
        self.assertEqual(_seqs(body), [])
        self.assertEqual(json.loads(body)["latest"], 8)

    def test_a_query_url_is_the_journal_and_a_state_url_is_not(self):
        self.assertTrue(feed_request(
            JOURNAL + "?limit=1500", JOURNAL))
        self.assertTrue(feed_request(
            JOURNAL + "?before_seq=7&limit=4000", JOURNAL))
        self.assertTrue(feed_request(
            JOURNAL + "?from_seq=8&wait=20", JOURNAL))
        self.assertFalse(feed_request(
            JOURNAL.replace("/feed", "/state") + "?initial=1",
            JOURNAL))
        answered = answer_captured_feed(
            _feed(), JOURNAL + "?limit=1", JOURNAL)
        self.assertEqual(_seqs(answered), [8])
        self.assertIsNone(answer_captured_feed(
            _feed(), JOURNAL.replace("/feed", "/state"), JOURNAL))


if __name__ == "__main__":
    unittest.main()
