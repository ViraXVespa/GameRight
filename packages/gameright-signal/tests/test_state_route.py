"""The state route (GR #1260): the state form's contract
over HTTP — the full record, the patch since a cursor and
its reset, the long series as points only, the point read —
and the size class of the first answer against the feed's
whole-window answer on the same journal.

The suite in unittest form — CI's suites run unittest
discovery in a plain interpreter, the house's standing form.
"""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

NOW = time.time()


def event(source_key, type_, at, **fields):
    fields.setdefault("provenance", "reported")
    fields.setdefault("ingress", "test")
    return make_event(type_, occurred_at=at, observed_at=at,
                      source_key=source_key, source_record={}, **fields)


class StateRouteTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        tokens.issue("reader")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(self.journal, tokens, "hook-secret")
        )
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.journal.append(event(
            "s1", "worker.started", NOW - 120, worker="w1",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1260"},
            summary="worker started", line="Building the state feed"))

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get(self, path):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}{path}", timeout=30) as r:
            return r.status, json.loads(r.read())

    def test_the_full_record_is_the_state_forms_shape(self):
        status, data = self.get("/state")
        self.assertEqual(status, 200)
        self.assertEqual(data["envelope"], "signaling-state/1")
        self.assertEqual(data["latest"], 1)
        state = data["state"]
        worker = state["workers"]["GameRight desk|w1"]
        self.assertTrue(worker["open"])
        self.assertEqual(worker["face"]["line"],
                         "Building the state feed")
        self.assertEqual(state["counts"]["workers"], 1)
        # The series is not the state composition's to
        # carry (GR #1690, the Author's ruling): it answers
        # behind its own route, bounded — the long read
        # below — and the state read carries current state
        # only.
        self.assertNotIn("series", state)
        self.assertNotIn("events", data)

    def test_a_patch_carries_only_what_moved(self):
        _, before = self.get("/state")
        self.journal.append(event(
            "s2", "worker.finished", time.time(), worker="w1",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1260"},
            summary="worker finished"))
        _, patch = self.get("/state?from_seq=1")
        self.assertTrue(patch["patch"])
        self.assertEqual(patch["from"], 1)
        self.assertEqual(patch["to"], 2)
        worker = patch["subjects"]["workers"]["GameRight desk|w1"]
        self.assertFalse(worker["open"])
        self.assertEqual(len(patch["transients"]), 1)
        self.assertEqual(patch["transients"][0]["type"],
                         "worker.finished")
        self.assertEqual(before["latest"], 1)

    def test_a_patch_over_a_firing_history_carries_the_latest_only(self):
        # GR #1497: a window fat with trigger firings made
        # every patch re-ship the evidence's whole history
        # — the fold wearing a patch label (the filing's
        # specimen: 18,336,850 bytes for a ~600-event delta).
        # The patch now carries the triggers' latest firing
        # per trigger and repo, the only firing the page
        # reads, so a small delta answers small.
        base = time.time() - 3000
        for i in range(300):
            self.journal.append(event(
                f"tf-{i}", "trigger.fired", base + i,
                repo="ViraXVespa/GameRight",
                refs={"trigger": ["wiring-consumer", "router-listen",
                                  "staffing"][i % 3],
                      "outcome": "delivered", "detail": ""},
                summary="trigger fired"))
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/state", timeout=60) as r:
            full_body = r.read()
        full = json.loads(full_body)
        # Three triggers, each fired many times: the standing
        # row is the latest firing per trigger and repo.
        self.assertEqual(len(full["state"]["triggers"]["fired"]), 3)
        cursor = full["latest"]
        self.journal.append(event(
            "tf-new", "trigger.fired", time.time(),
            repo="ViraXVespa/GameRight",
            refs={"trigger": "wiring-consumer",
                  "outcome": "delivered", "detail": ""},
            summary="trigger fired"))
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/state?from_seq={cursor}",
                timeout=60) as r:
            patch_body = r.read()
        patch = json.loads(patch_body)
        self.assertTrue(patch["patch"])
        fired = patch["subjects"]["triggers"]["fired"]
        self.assertEqual(len(fired), 3)
        self.assertEqual(
            {row["key"] for row in fired},
            {"wiring-consumer", "router-listen", "staffing"})

    def test_the_initial_answer_is_bounded_and_previews_the_record(self):
        # GR #1354: the first paint's own read — the bounded
        # slice, marked as such, standing at the same head
        # as the whole record it previews, its open subjects
        # the record's own, value for value.
        self.journal.append(event(
            "s2", "worker.started", NOW - 60, worker="w2",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1261"},
            summary="worker started"))
        self.journal.append(event(
            "s3", "worker.finished", NOW - 30, worker="w2",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1261"},
            summary="worker finished"))
        status, data = self.get("/state?initial=1")
        self.assertEqual(status, 200)
        self.assertTrue(data["initial"])
        _, full = self.get("/state")
        self.assertEqual(data["latest"], full["latest"])
        bounded = data["state"]
        self.assertEqual(
            list(bounded["workers"]), ["GameRight desk|w1"])
        self.assertEqual(
            bounded["workers"]["GameRight desk|w1"],
            full["state"]["workers"]["GameRight desk|w1"])
        self.assertEqual(bounded["counts"],
                         full["state"]["counts"])
        self.assertNotIn("GameRight#1261", bounded["items"])
        self.assertIn("GameRight#1260", bounded["items"])

    def test_a_cursor_ahead_of_the_head_resets(self):
        _, data = self.get("/state?from_seq=99")
        self.assertTrue(data["reset"])
        self.assertIn("state", data)
        self.assertNotIn("patch", data)

    def test_the_long_series_is_points_and_no_events(self):
        _, data = self.get("/state?series=long")
        self.assertGreaterEqual(len(data["series"]["pts"]), 1)
        self.assertEqual(data["series"]["pts"][-1]["workers"], 1)
        self.assertNotIn("events", json.dumps(data))

    def test_the_point_read_folds_at_the_moment(self):
        _, before = self.get(f"/state?at={NOW - 200}")
        _, after = self.get(f"/state?at={NOW}")
        self.assertEqual(before["workers"], 0)
        self.assertEqual(after["workers"], 1)

    def test_the_first_answer_is_a_fraction_of_the_feed(self):
        # A bulk journal in the live window's shape: two
        # thousand movements over a handful of standing
        # subjects. The feed's whole-window answer carries
        # every event; the state answer carries the fold.
        base = time.time() - 3000
        for i in range(2000):
            self.journal.append(event(
                f"bulk-{i}", "worker.activity", base + i,
                worker="w1", sub_contact="GameRight desk",
                summary=f"step {i}"))
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/feed", timeout=60) as r:
            feed_bytes = len(r.read())
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/state", timeout=60) as r:
            state_bytes = len(r.read())
        self.assertLess(state_bytes, feed_bytes // 4,
                        f"state {state_bytes} vs feed {feed_bytes}")


class AutomaticPresenceRouteTests(unittest.TestCase):
    """GR #1323: presence is automatic at the endpoint, and
    the view scope is opt-in configuration the state form
    carries — never a filter on the record.

    The specimen desk is a publisher the deployment never
    provisioned: it holds a token and publishes a worker
    event naming no desk. Its worker stands on the board
    under the publisher's own name, with no desk
    declaration anywhere in the path."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        self.tokens = TokenStore(self.tmp_path / "tokens.json")
        self.grok_token = self.tokens.issue("grok")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, self.tokens, "hook-secret",
                         view_scope=("GameRight desk",)))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()
        self.journal.append(event(
            "s1", "worker.started", NOW - 120, worker="w1",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1323"},
            summary="worker started", line="Wiring automatic presence"))

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get(self, path):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}{path}", timeout=30) as r:
            return r.status, json.loads(r.read())

    def post_event(self, body, token):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/events",
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {token}",
                     "Content-Type": "application/json"},
            method="POST")
        with urllib.request.urlopen(request, timeout=30) as r:
            return r.status, json.loads(r.read())

    def test_a_deskless_worker_event_stands_under_its_publisher(self):
        status, _ = self.post_event({
            "type": "worker.started",
            "source_key": "grok:w1:started",
            "occurred_at": NOW - 60,
            "worker": "grok-w1",
            "summary": "Worker grok-w1 started",
        }, self.grok_token)
        self.assertEqual(status, 202)
        _, data = self.get("/state")
        state = data["state"]
        self.assertIn("grok", state["desks"])
        worker = state["workers"]["grok|grok-w1"]
        self.assertTrue(worker["open"])
        # The desk set (GR #1436): the declared population,
        # plus the two desks standing on their workers'
        # lifecycles in this journal — the setUp's
        # "GameRight desk" and this publisher's "grok".
        self.assertEqual(state["counts"]["desks"],
                         len(statefold.HOUSE_DESKS) + 2)
        self.assertEqual(state["counts"]["workers"], 2)

    def test_a_stated_desk_is_kept_over_the_publishers_name(self):
        status, _ = self.post_event({
            "type": "worker.started",
            "source_key": "grok:w2:started",
            "occurred_at": NOW - 60,
            "worker": "grok-w2",
            "sub_contact": "Isekai",
            "summary": "Worker grok-w2 started",
        }, self.grok_token)
        self.assertEqual(status, 202)
        _, data = self.get("/state")
        self.assertIn("Isekai", data["state"]["desks"])
        self.assertIn("Isekai|grok-w2", data["state"]["workers"])

    def test_the_view_scope_rides_the_answer_and_filters_nothing(self):
        _, data = self.get("/state")
        self.assertEqual(data["view_scope"], ["GameRight desk"])
        # The record is served whole: the scope is the
        # viewer's to honor, never the server's filter.
        self.assertIn("GameRight desk", data["state"]["desks"])
        _, initial = self.get("/state?initial=1")
        self.assertEqual(initial["view_scope"], ["GameRight desk"])


class WholeHouseDefaultTests(unittest.TestCase):
    """GR #1323: with no scope declared, the state form's
    answer carries none — the whole house is the default
    view, all desks and all workers at all times."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        tokens.issue("reader")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(self.journal, tokens, "hook-secret")
        )
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def test_no_scope_declared_reads_as_the_whole_house(self):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/state", timeout=30) as r:
            data = json.loads(r.read())
        self.assertIsNone(data["view_scope"])


if __name__ == "__main__":
    unittest.main()
