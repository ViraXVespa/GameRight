from __future__ import annotations
from stateviewkit import *  # noqa: F401,F403
import dataclasses
import time
import unittest
from gameright.signal.envelope import Event  # noqa: E402


class StateView_part4:
    def test_the_series_function_is_gone_and_an_append_stands(self):
        row = self.db.execute(
            "SELECT COUNT(*) FROM pg_proc "
            "WHERE proname = 'signal_series_json'"
        ).fetchone()
        self.assertEqual(int(row[0]), 0)
        now = int(time.time())
        raw = Event.from_dict({
            "event_id": "stand-1", "type": "worker.started",
            "occurred_at": now - 10, "observed_at": now - 10,
            "provenance": "reported", "source_key": "stand:1",
            "source_hash": "", "ingress": "test",
            "sub_contact": "GameRight", "worker": "w1",
            "refs": {}, "summary": "worker started",
            "line": "standing", "repo": "", "seq": 1,
        })
        self.journal.append(dataclasses.replace(raw, repo=raw.repo or ""))
        latest, record = self.journal.state_record(now)
        self.assertEqual(latest, 1)
        self.assertEqual(
            record["workers"]["GameRight|w1"]["face"]["line"], "standing")
        self.assertTrue(record["workers"]["GameRight|w1"]["open"])
        self.assertEqual(self.journal.count(), 1)
        health = self.journal.health()
        self.assertEqual(health.events, 1)
        self.assertEqual(health.chain_verified_through, 0)
        self.assertTrue(self.journal.verify().ok)


if __name__ == "__main__":
    unittest.main()
