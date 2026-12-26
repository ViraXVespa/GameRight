from __future__ import annotations
from stateroutekit import *  # noqa: F401,F403
import json
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from stateroutekit import NOW, event
from test_state_route_2 import StateRoute_part2


class StateRouteTests(unittest.TestCase, StateRoute_part2):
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
        # GR #1696: the patch is the diff of the bounded
        # records its two ends stand on. A finish inside
        # the window removes its worker — and the item the
        # worker held — by removal, never by re-shipping
        # the closed rows as upserts against a held record
        # that never carried them; the only subject is the
        # desk whose record the movement changed.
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
        self.assertEqual(patch["removals"], {
            "workers": ["GameRight desk|w1"],
            "items": ["GameRight#1260"],
        })
        self.assertNotIn("workers", patch["subjects"])
        self.assertNotIn("items", patch["subjects"])
        self.assertEqual(list(patch["subjects"]["desks"]),
                         ["GameRight desk"])
        self.assertEqual(len(patch["transients"]), 1)
        self.assertEqual(patch["transients"][0]["type"],
                         "worker.finished")
        self.assertEqual(before["latest"], 1)

    def test_a_cursor_the_serve_no_longer_keeps_resets(self):
        # GR #1696: a patch stands on the bounded record
        # the serve stood at the reader's cursor. A cursor
        # that was never a served head — its record was
        # never the serve's to keep — is answered with a
        # fresh bounded record under reset, never a patch
        # computed against a record the reader never
        # stood on.
        self.journal.append(event(
            "s2", "worker.activity", time.time(), worker="w1",
            sub_contact="GameRight desk", summary="step"))
        _, data = self.get("/state?from_seq=1")
        self.assertTrue(data["reset"])
        self.assertNotIn("patch", data)
        self.assertIn("state", data)
        self.assertEqual(data["to"], 2)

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
                      "outcome": "failed", "detail": ""},
                summary="trigger fired"))
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/state", timeout=60) as r:
            full_body = r.read()
        full = json.loads(full_body)
        # Three triggers, each fired many times: the standing
        # row is the latest tracked firing per trigger and
        # repo (the failed firings, GR #1728).
        self.assertEqual(len(full["state"]["triggers"]["fired"]), 3)
        cursor = full["latest"]
        self.journal.append(event(
            "tf-new", "trigger.fired", time.time(),
            repo="ViraXVespa/GameRight",
            refs={"trigger": "wiring-consumer",
                  "outcome": "failed", "detail": ""},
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
