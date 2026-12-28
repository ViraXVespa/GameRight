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
from gameright.signal.publish.page_shape import project_public_state
from gameright.signal.tokens import TokenStore
from gameright.signal import publish


def _composition():
    return {
        "presentation": {
            "generation": 7,
            "refreshed_at": "2026-12-27T00:00:00",
            "keys": ["issues"],
            "form": "full",
        },
        "state": {
            "issues": [{
                "id": 2301,
                "state": "open",
                "title": "a standing issue",
                "repo_owner": "ViraXVespa",
                "repo_name": "GameRight",
                "number": 2301,
                "body": "the issue text stays behind the token",
            }],
            "pull_requests": [],
            "wake_entries": [{"body": "a wake"}],
            "relay_entries": [{"body": "a relay"}],
            "surface_observations": [{"worker": "seat-1"}],
            "groupings": [{"id": 1}],
            "relations": [{"id": 1}],
            "resources": {
                "queue": [{
                    "id": 4, "queue": "gpu", "state": "queued",
                    "note": "not read",
                }],
                "worktrees": [{"id": 9, "path": "secret"}],
            },
            "figures": {"header": 1},
            "journal": {"total": 4, "events": [1, 2, 3]},
            "windowEvents": 3,
            "counts": {"workers": 1, "issues": 99},
            "workers": [{
                "id": 1,
                "name": "seat-1",
                "standing": "open",
                "parent_id": 2,
                "desk_name": "GameRight",
                "kind": "seat",
            }],
            "desks": {
                "GameRight": {"workers": ["seat-1"], "room": "hall"},
            },
        },
    }


def _payload():
    document = _composition()
    return {
        "envelope": "signaling-state/1",
        "served_at": 1.0,
        "state": document["state"],
        "presentation": document["presentation"],
        "viewers": 1,
        "view_scope": None,
        "series": {
            "t0": 0, "t1": 600,
            "pts": [{"t": 1, "desks": 1, "workers": 1, "users": 0,
                     "served_at": 1.0}],
            "raw": True,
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
    def test_the_public_answer_keeps_the_domain_life_only(self):
        projected = project_public_state(_payload())
        self.assertEqual(projected["envelope"], "signaling-state/1")
        self.assertEqual(projected["presentation"], {"generation": 7})
        self.assertEqual(projected["state"]["workers"], [{
            "id": 1, "name": "seat-1", "standing": "open",
            "parent_id": 2, "desk_name": "GameRight",
        }])
        self.assertEqual(projected["state"]["issues"], [{
            "id": 2301, "state": "open", "title": "a standing issue",
            "repo_owner": "ViraXVespa", "repo_name": "GameRight",
            "number": 2301,
        }])
        self.assertEqual(projected["state"]["pull_requests"], [])
        self.assertEqual(projected["state"]["resources"], {
            "queue": [{"id": 4, "queue": "gpu", "state": "queued"}],
        })
        self.assertEqual(projected["state"]["figures"], {"header": 1})
        self.assertEqual(projected["series"], {
            "t0": 0, "t1": 600,
            "pts": [{"t": 1, "desks": 1, "workers": 1, "users": 0}],
        })
        for panel in (
            "wake_entries", "relay_entries", "surface_observations",
            "groupings", "relations", "journal", "desks",
        ):
            self.assertNotIn(panel, projected["state"])
        self.assertNotIn("kind", projected["state"]["workers"][0])
        self.assertNotIn("body", projected["state"]["issues"][0])

    def test_a_missing_answer_projects_to_an_empty_state(self):
        self.assertEqual(project_public_state(None), {})
        self.assertEqual(project_public_state({}), {"state": {}})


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
        self.assertEqual(set(body), {
            "envelope", "served_at", "state", "presentation",
            "viewers", "view_scope", "series",
        })
        self.assertIsInstance(body["state"]["workers"], list)
        self.assertIsInstance(body["state"]["issues"], list)
        self.assertEqual(body["presentation"], {"generation": 7})
        self.assertEqual(body["envelope"], "signaling-state/1")
        self.assertNotIn("wake_entries", body["state"])
        self.assertNotIn("worktrees", body["state"].get("resources", {}))
        self.assertNotIn("kind", body["state"]["workers"][0])
        self.assertNotIn("body", body["state"]["issues"][0])
        self.assertEqual(self.domain.samples, 1)

    def test_a_bad_token_is_the_page_shape(self):
        status, body = self._read({"Authorization": "Bearer nope"})
        self.assertEqual(status, 200)
        self.assertEqual(body["presentation"], {"generation": 7})
        self.assertNotIn("wake_entries", body["state"])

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
        self.assertEqual(body["presentation"]["keys"], ["issues"])
        self.assertIn("worktrees", body["state"]["resources"])
        self.assertEqual(
            body["state"]["issues"][0]["body"],
            "the issue text stays behind the token")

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
