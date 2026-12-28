"""The public /state read is the page's shape (GR #2301)."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from gameright.signal.githubadapter import AdapterConfig
from gameright.signal.publish.page_shape import project_page_state
from gameright.signal.tokens import TokenStore
from gameright.signal import publish


def _composition():
    return {
        "presentation": {
            "generation": 7,
            "refreshed_at": "2026-12-27T00:00:00",
        },
        "state": {
            "issues": [{
                "title": "a standing issue",
                "repo_owner": "ViraXVespa",
                "repo_name": "GameRight",
            }],
            "pull_requests": [],
            "wake_entries": [{"body": "a wake"}],
            "figures": {"header": 1},
            "journal": {"total": 4, "events": [1, 2, 3]},
            "windowEvents": 3,
            "counts": {"workers": 1, "issues": 99},
            "workers": [{
                "name": "seat-1",
                "open": True,
                "desk": "GameRight",
                "last": 10,
                "openItem": "GameRight#2301",
                "face": {"line": "working", "mood": "calm"},
                "kind": "seat",
            }],
            "desks": {
                "GameRight": {"workers": ["seat-1"], "room": "hall"},
            },
        },
    }


class _Domain:
    def __init__(self, document):
        self.document = document
        self.samples = 0

    def read_state(self):
        return self.document

    def read_series(self, served_at):
        return {"pts": [{"served_at": served_at, "desks": 1}]}

    def note_sample(self, served_at, watching, document):
        self.samples += 1


class PageShapeTests(unittest.TestCase):
    def test_the_projection_keeps_the_page_fields_only(self):
        projected = project_page_state(_composition()["state"])
        self.assertEqual(projected, {
            "journal": {"total": 4},
            "windowEvents": 3,
            "counts": {"workers": 1},
            "workers": [{
                "name": "seat-1",
                "open": True,
                "desk": "GameRight",
                "last": 10,
                "openItem": "GameRight#2301",
                "face": {"line": "working"},
            }],
            "desks": {"GameRight": {"workers": ["seat-1"]}},
        })

    def test_a_missing_state_projects_to_nothing(self):
        self.assertEqual(project_page_state(None), {})
        self.assertEqual(project_page_state({}), {})


class ServedStateTests(unittest.TestCase):
    def setUp(self):
        self.domain = _Domain(_composition())
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        tokens = TokenStore(os.path.join(self._tmp.name, "tokens.json"))
        self.token = tokens.issue("gameright")
        handler = publish.make_domain_handler(
            self.domain, tokens, "test-secret", AdapterConfig())
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.port = self.server.server_address[1]

    def _read(self, headers=None):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/state",
            headers=headers or {}, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def test_the_unauthenticated_read_is_the_page_shape(self):
        status, body = self._read()
        self.assertEqual(status, 200)
        self.assertEqual(set(body), {"state"})
        self.assertEqual(body["state"], project_page_state(_composition()["state"]))
        self.assertNotIn("issues", body["state"])
        self.assertNotIn("wake_entries", body["state"])
        self.assertNotIn("mood", body["state"]["workers"][0]["face"])
        self.assertEqual(self.domain.samples, 1)

    def test_a_bad_token_is_the_page_shape(self):
        status, body = self._read({"Authorization": "Bearer nope"})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), {"state"})

    def test_the_token_bearing_read_is_the_full_state(self):
        status, body = self._read({"Authorization": f"Bearer {self.token}"})
        self.assertEqual(status, 200)
        self.assertEqual(body["state"]["issues"][0]["title"], "a standing issue")
        self.assertEqual(body["state"]["figures"], {"header": 1})
        self.assertIn("wake_entries", body["state"])
        self.assertEqual(body["presentation"]["generation"], 7)
        self.assertIn("series", body)
        self.assertIn("viewers", body)
        self.assertIn("served_at", body)
        self.assertEqual(body["state"]["workers"][0]["kind"], "seat")
        self.assertEqual(body["state"]["workers"][0]["face"]["mood"], "calm")

    def test_not_ready_answers_before_either_shape(self):
        self.domain.document = {"presentation": {"generation": None}, "state": {}}
        status, body = self._read()
        self.assertEqual(status, 503)
        self.assertIn("does not stand yet", body["error"])
        status, body = self._read({"Authorization": f"Bearer {self.token}"})
        self.assertEqual(status, 503)
        self.assertEqual(self.domain.samples, 0)


if __name__ == "__main__":
    unittest.main()
