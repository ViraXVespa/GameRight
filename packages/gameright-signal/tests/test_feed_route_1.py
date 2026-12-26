from __future__ import annotations
from feedroutekit import *  # noqa: F401,F403
import json
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import PAGE_ORIGIN, ViewerWindow, make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from feedroutekit import HOUR, event
from test_feed_route_2 import FeedRoute_part2


class FeedRouteTests(unittest.TestCase, FeedRoute_part2):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        tokens.issue("reader")
        self.tokens = tokens
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(self.journal, tokens, "hook-secret")
        )
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get_feed(self, forwarded_for=None, query=""):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/feed{query}")
        if forwarded_for is not None:
            request.add_header("X-Forwarded-For", forwarded_for)
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.headers, json.loads(response.read())

    def test_feed_is_public_and_contract_shaped(self):
        now = time.time()
        self.journal.append(event("feed:1", now - 60))
        status, headers, body = self.get_feed()  # no Authorization header sent
        self.assertEqual(status, 200)
        self.assertEqual(set(body),
                         {"envelope", "served_at", "viewers", "latest",
                          "journalTotal", "events"})
        # The journal's own length rides the answer (GR
        # #1542): the page's feed-life journal figure reads
        # it, never the window's event count.
        self.assertEqual(body["journalTotal"], 1)
        self.assertEqual(body["envelope"], "signaling-journal/1")
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), PAGE_ORIGIN)
        self.assertEqual(len(body["events"]), 1)
        self.assertEqual(body["events"][0]["source_key"], "feed:1")
        # The sequence rides every served event, and the
        # envelope names the journal's head (GR #1223): the
        # cursor the page's delta gather stands on.
        self.assertEqual(body["events"][0]["seq"], 1)
        self.assertEqual(body["latest"], 1)

    def test_feed_limit_serves_the_newest_slice(self):
        now = time.time()
        for i in range(5):
            self.journal.append(event(f"feed:slice:{i}", now - 300 + i * 60))
        _, _, body = self.get_feed(query="?limit=2")
        keys = [ev["source_key"] for ev in body["events"]]
        self.assertEqual(keys, ["feed:slice:3", "feed:slice:4"])
        self.assertEqual(body["latest"], 5)

    def test_feed_before_seq_walks_the_backfill(self):
        now = time.time()
        for i in range(6):
            self.journal.append(event(f"feed:back:{i}", now - 600 + i * 60))
        # The newest slice a first paint would take...
        _, _, first = self.get_feed(query="?limit=2")
        earliest = min(ev["seq"] for ev in first["events"])
        # ...and the stage below it: the two newest under it.
        _, _, stage = self.get_feed(
            query=f"?before_seq={earliest}&limit=2")
        keys = [ev["source_key"] for ev in stage["events"]]
        self.assertEqual(keys, ["feed:back:2", "feed:back:3"])
        self.assertEqual(stage["latest"], 6)

    def test_feed_from_seq_serves_only_the_delta(self):
        now = time.time()
        for i in range(3):
            self.journal.append(event(f"feed:delta:{i}", now - 300 + i * 60))
        _, _, body = self.get_feed(query="?from_seq=1")
        keys = [ev["source_key"] for ev in body["events"]]
        self.assertEqual(keys, ["feed:delta:1", "feed:delta:2"])
        _, _, caught_up = self.get_feed(query="?from_seq=3")
        self.assertEqual(caught_up["events"], [])
        self.assertEqual(caught_up["latest"], 3)

    def test_feed_delta_stays_inside_the_window(self):
        now = time.time()
        self.journal.append(event("feed:delta:old", now - 25 * HOUR))
        self.journal.append(event("feed:delta:new", now - 60))
        _, _, body = self.get_feed(query="?from_seq=0")
        keys = [ev["source_key"] for ev in body["events"]]
        self.assertEqual(keys, ["feed:delta:new"])

    def test_feed_wait_wakes_on_an_append(self):
        # The notification form (GR #1223): a delta gather with
        # a wait stands until the endpoint's next append lands,
        # then returns with the movement — it does not ride
        # out the wait, and it does not poll.
        now = time.time()
        self.journal.append(event("feed:wait:0", now - 60))
        token = self.tokens.issue("waiter")

        def append_later():
            time.sleep(0.5)
            request = urllib.request.Request(
                f"http://127.0.0.1:{self.port}/events",
                data=json.dumps({
                    "type": "issue.updated",
                    "source_key": "feed:wait:1",
                    "occurred_at": time.time(),
                    "summary": "event feed:wait:1",
                }).encode("utf-8"),
                headers={"Authorization": f"Bearer {token}",
                         "Content-Type": "application/json"},
                method="POST")
            with urllib.request.urlopen(request, timeout=10) as response:
                response.read()

        started = time.time()
        thread = threading.Thread(target=append_later)
        thread.start()
        _, _, body = self.get_feed(query="?from_seq=1&wait=10")
        elapsed = time.time() - started
        thread.join()
        keys = [ev["source_key"] for ev in body["events"]]
        self.assertEqual(keys, ["feed:wait:1"])
        self.assertLess(elapsed, 5)

    def test_feed_wait_lapses_quietly(self):
        _, _, body = self.get_feed(query="?from_seq=0&wait=1")
        self.assertEqual(body["events"], [])

    def test_feed_served_at_is_the_serve_moment(self):
        before = time.time()
        _, _, body = self.get_feed()
        after = time.time()
        self.assertLessEqual(before, body["served_at"])
        self.assertLessEqual(body["served_at"], after)

    def test_feed_window_is_24_hours(self):
        now = time.time()
        self.journal.append(event("feed:old", now - 25 * HOUR))
        self.journal.append(event("feed:edge", now - 23 * HOUR))
        self.journal.append(event("feed:fresh", now - HOUR))
        _, _, body = self.get_feed()
        keys = [ev["source_key"] for ev in body["events"]]
        self.assertEqual(keys, ["feed:edge", "feed:fresh"])

    def test_feed_orders_by_occurred_at_not_append_order(self):
        now = time.time()
        self.journal.append(event("feed:later", now - HOUR))
        self.journal.append(event("feed:earlier", now - 2 * HOUR))
        _, _, body = self.get_feed()
        keys = [ev["source_key"] for ev in body["events"]]
        self.assertEqual(keys, ["feed:earlier", "feed:later"])

    def test_feed_empty_journal(self):
        status, _, body = self.get_feed()
        self.assertEqual(status, 200)
        self.assertEqual(body["events"], [])

    def test_feed_serves_an_authored_line_with_its_provenance(self):
        now = time.time()
        self.journal.append(make_event(
            "worker.started", occurred_at=now - HOUR, observed_at=now - HOUR,
            provenance="reported", source_key="feed:authored", source_record={},
            ingress="test", repo="ViraXVespa/GameRight",
            summary="Worker w-1 started (GameRight#951)",
            line="Giving the board a voice an outside viewer can follow",
        ))
        _, _, body = self.get_feed()
        (served,) = body["events"]
        self.assertEqual(
            served["line"], "Giving the board a voice an outside viewer can follow"
        )
        self.assertEqual(served["line_source"], "authored")
