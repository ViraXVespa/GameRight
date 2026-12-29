"""The public /state read is the page's shape (GR #2301)."""

from __future__ import annotations

import gzip
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock

from gameright.signal import domainread, publish
from gameright.signal.githubadapter import AdapterConfig
from gameright.signal.privacy import PrivacyMarks
from gameright.signal.publish.domain_serve_health import (
    PublicDocumentComposer)
from gameright.signal.publish.page_shape import project_public_state
from surfaceauthkit import registry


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
        self.read_state_calls = 0
        self.read_public_state_calls = 0

    def state_generation(self):
        return self.document["presentation"].get("generation")

    def read_state(self):
        self.read_state_calls += 1
        return self.document

    def read_public_state(self):
        # The stored public document, in the form the
        # refresh's composer stores it (GR #2420,
        # slice 3): the projection of the standing
        # document, under the generation it was
        # composed from — nothing stands while no
        # composition stands.
        self.read_public_state_calls += 1
        if self.document["presentation"].get("generation") is None:
            return None
        return project_public_state({
            "envelope": "signaling-state/1",
            "state": self.document["state"],
            "presentation": self.document["presentation"],
        })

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
            "id": 1, "name": "seat-1", "kind": "seat",
            "standing": "open",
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
        self.assertNotIn("body", projected["state"]["issues"][0])

    def test_a_missing_answer_projects_to_an_empty_state(self):
        self.assertEqual(project_public_state(None), {})
        self.assertEqual(project_public_state({}), {"state": {}})


def _live_shaped_state():
    """The layer's document in the live population's
    shape (GR #2680): standing rows in their hundreds,
    most of them stale, beside the members in every
    standing the page's reads distinguish."""
    worker = {
        "standing": "open", "parent_id": None,
        "current_item": None, "last_movement": None,
        "stale": False, "stale_since": None,
        "quiet_kind": None, "quiet_object": None,
        "door": None, "kind": "",
    }
    issue = {
        "repo_owner": "ViraXVespa", "repo_name": "GameRight",
        "is_claimed": False, "claimed_by": None,
        "claimed_by_name": None, "claimed_by_desk_name": None,
        "claimed_at": None, "milestone": None,
    }
    return {
        "workers": [
            dict(worker, id=1, name="GameRight",
                 desk_name="GameRight", kind="desk"),
            dict(worker, id=2, name="gr-live-seat",
                 desk_name="GameRight", parent_id=1),
            dict(worker, id=3, name="gr-stale-seat",
                 desk_name="GameRight", parent_id=1, stale=True,
                 stale_since="2026-12-29T00:00:00+00:00"),
            dict(worker, id=4, name="dd-stale-root",
                 desk_name="dd-stale-root", stale=True,
                 stale_since="2026-12-29T00:00:00+00:00"),
            dict(worker, id=5, name="gr-live-root",
                 desk_name="gr-live-root"),
            dict(worker, id=None, name="a-row-without-a-desk",
                 desk_name=None),
            dict(worker, id=6, name="gr-finished-seat",
                 desk_name="GameRight", standing="finished"),
        ],
        "issues": [
            dict(issue, id=11, number=101, state="open",
                 title="an open issue"),
            dict(issue, id=12, number=102, state="closed",
                 title="a claimed closed issue", is_claimed=True,
                 claimed_by=2),
            dict(issue, id=13, number=103, state="closed",
                 title="a closed unclaimed issue"),
        ],
        "pull_requests": [
            dict(issue, number=201, state="open",
                 title="an open pull request"),
            dict(issue, number=202, state="merged",
                 title="a merged pull request"),
            dict(issue, number=203, state="closed",
                 title="a closed pull request"),
        ],
        "flag_stops": [
            {"worker_id": 2, "open": True, "species": "checkpoint",
             "act": "", "tree": "", "stopped_at": None},
            {"worker_id": 3, "open": False, "species": "checkpoint",
             "act": "", "tree": "", "stopped_at": None},
        ],
        "corrections": [
            {"kind": "restated", "ground": f"ground {n}"}
            for n in range(7)
        ],
        "conditions": [
            {"condition": "worker-stale", "key": "w3",
             "ground": "a standing instance"},
        ],
        "work_records": [{
            "repo_owner": "ViraXVespa", "repo_name": "GameRight",
            "number": 301, "title": "landed work",
            "worker_name": "gr-live-seat", "desk": "GameRight",
            "door": None, "finished_at": None, "outcome": "landed",
        }],
        "triggers": [{
            "name": "queue-poller", "last_fire_at": None,
            "last_success_at": None, "failed_fires": 0,
        }],
        "resources": {"queue": [
            {"id": 1, "queue": "gpu", "state": "started",
             "worker_name": "a job", "kind": "job",
             "started_at": None, "issue_number": None},
            {"id": 2, "queue": "gpu", "state": "queued",
             "worker_name": "a staged job", "kind": "job",
             "started_at": None, "issue_number": None},
            {"id": 3, "queue": "gpu", "state": "finished",
             "worker_name": "a done job", "kind": "job",
             "started_at": None, "issue_number": None},
            {"id": 4, "queue": "cpu", "state": "failed",
             "worker_name": "a failed job", "kind": "job",
             "started_at": None, "issue_number": None},
        ]},
        "figures": {"facepalm": 1},
    }


class PublicViewTests(unittest.TestCase):
    def test_the_view_carries_what_the_page_displays(self):
        # GR #2680: the public composition is a view,
        # composed at the serve for what the page
        # displays. The rows no panel draws and no
        # figure counts do not travel; the standing
        # extent travels as a figure.
        projected = project_public_state({
            "envelope": "signaling-state/1", "served_at": 1.0,
            "state": _live_shaped_state(),
            "presentation": {"generation": 9},
        })
        state = projected["state"]
        self.assertEqual(
            [w["name"] for w in state["workers"]],
            ["GameRight", "gr-live-seat", "gr-live-root"])
        self.assertEqual(state["extents"], {"workers": 6})
        self.assertEqual(
            [i["number"] for i in state["issues"]], [101, 102])
        self.assertEqual(
            [p["number"] for p in state["pull_requests"]], [201])
        self.assertEqual(
            [f["worker_id"] for f in state["flag_stops"]], [2])
        self.assertEqual(
            [c["kind"] for c in state["corrections"]],
            ["restated"] * 7)
        self.assertEqual(
            [c.get("ground") for c in state["corrections"]],
            ["ground 0", "ground 1", "ground 2", "ground 3",
             "ground 4", None, None])
        self.assertEqual(
            [q["state"] for q in state["resources"]["queue"]],
            ["started", "queued"])
        # The members the page displays whole travel
        # whole: the noticing's conditions, the Board's
        # landed work, the triggers, the figures.
        self.assertEqual(len(state["conditions"]), 1)
        self.assertEqual(len(state["work_records"]), 1)
        self.assertEqual(len(state["triggers"]), 1)
        self.assertEqual(state["figures"], {"facepalm": 1})

    def test_a_document_without_workers_carries_no_extent(self):
        projected = project_public_state({
            "state": {"issues": []},
            "presentation": {"generation": 1},
        })
        self.assertNotIn("extents", projected["state"])
        self.assertNotIn("workers", projected["state"])


class ServedStateTests(unittest.TestCase):
    def setUp(self):
        self.domain = _Domain(_composition())
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        tokens, signed = registry(self._tmp.name)
        self.signed = signed["muse"]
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

    def _read_raw(self, headers=None, path="/state"):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            headers=headers or {}, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, response.headers, response.read()
        except urllib.error.HTTPError as err:
            return err.code, err.headers, err.read()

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
        # The worker row's kind stands in the page shape
        # (GR #2669): the layer's desk fact, which the
        # page's Desks figure reads — carried deliberately,
        # where the credentialed read carries it beside
        # the panels the public shape withholds.
        self.assertEqual(body["state"]["workers"][0]["kind"], "seat")
        self.assertNotIn("body", body["state"]["issues"][0])
        self.assertEqual(self.domain.samples, 1)

    def test_a_bad_token_is_the_page_shape(self):
        status, body = self._read({"Authorization": "Bearer nope"})
        self.assertEqual(status, 200)
        self.assertEqual(body["presentation"], {"generation": 7})
        self.assertNotIn("wake_entries", body["state"])

    def test_the_token_bearing_read_is_the_full_state(self):
        status, body = self._read(self.signed)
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
        status, body = self._read(self.signed)
        self.assertEqual(status, 503)
        self.assertEqual(self.domain.samples, 0)

    def test_the_answer_carries_the_generation_as_its_validator(self):
        # GR #2420, slice 1: the 200 names the standing
        # generation in the weak form, on both reads.
        status, headers, raw = self._read_raw()
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("ETag"), 'W/"7"')
        status, headers, raw = self._read_raw(self.signed)
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("ETag"), 'W/"7"')

    def test_a_held_generation_answers_not_modified_without_composing(self):
        # The poll's new shape: the validator the reader
        # holds answers 304 — no body, and the composed
        # document was never fetched for it (the read
        # count and the sample count stand where the
        # unconditional read left them).
        status, body = self._read()
        self.assertEqual(status, 200)
        self.assertEqual(self.domain.read_state_calls, 0)
        self.assertEqual(self.domain.read_public_state_calls, 1)
        self.assertEqual(self.domain.samples, 1)
        status, headers, raw = self._read_raw(
            {"If-None-Match": 'W/"7"'})
        self.assertEqual(status, 304)
        self.assertEqual(raw, b"")
        self.assertEqual(headers.get("ETag"), 'W/"7"')
        self.assertEqual(self.domain.read_state_calls, 0)
        self.assertEqual(self.domain.read_public_state_calls, 1)
        self.assertEqual(self.domain.samples, 1)

    def test_the_strong_spelling_of_the_validator_matches(self):
        # Weak comparison: the strong spelling of the
        # same opaque tag names the same generation.
        status, headers, raw = self._read_raw(
            {"If-None-Match": '"7"'})
        self.assertEqual(status, 304)
        status, headers, raw = self._read_raw(
            {"If-None-Match": "*"})
        self.assertEqual(status, 304)

    def test_a_stale_validator_takes_the_full_answer(self):
        status, headers, raw = self._read_raw(
            {"If-None-Match": 'W/"6"'})
        self.assertEqual(status, 200)
        body = json.loads(raw.decode("utf-8"))
        self.assertEqual(body["presentation"], {"generation": 7})
        self.assertEqual(headers.get("ETag"), 'W/"7"')
        self.assertEqual(self.domain.read_state_calls, 0)
        self.assertEqual(self.domain.read_public_state_calls, 1)

    def test_the_public_read_never_fetches_the_composed_document(self):
        # GR #2420, slice 3: the public leg's whole
        # composition stands at refresh — a read of the
        # composed document that refuses outright cannot
        # touch the public answer.
        def refuse():
            raise AssertionError("the composed document was fetched")
        self.domain.read_state = refuse
        status, body = self._read()
        self.assertEqual(status, 200)
        self.assertEqual(body["presentation"], {"generation": 7})
        self.assertEqual(self.domain.read_public_state_calls, 1)
        self.assertEqual(self.domain.samples, 1)

    def test_a_conditional_read_before_any_composition_is_not_ready(self):
        self.domain.document = {"presentation": {"generation": None}, "state": {}}
        status, headers, raw = self._read_raw(
            {"If-None-Match": 'W/"7"'})
        self.assertEqual(status, 503)
        self.assertIn("does not stand yet",
                      json.loads(raw.decode("utf-8"))["error"])
        self.assertEqual(self.domain.read_state_calls, 0)

    def test_the_state_answer_travels_gzipped_when_offered(self):
        # GR #2420, slice 2: offered gzip, the wire body
        # is the gzip of the plain answer — smaller, and
        # the same document when opened.
        document = _composition()
        document["state"]["issues"][0]["title"] = (
            "a standing issue " + "x" * 3000)
        self.domain.document = document
        status, plain_headers, plain = self._read_raw(
            {"Accept-Encoding": "identity"})
        self.assertEqual(status, 200)
        self.assertIsNone(plain_headers.get("Content-Encoding"))
        status, headers, raw = self._read_raw(
            {"Accept-Encoding": "gzip"})
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Content-Encoding"), "gzip")
        self.assertLess(len(raw), len(plain))
        # The same document when opened: the two reads
        # are two answers, so their served moments
        # differ and stand outside the comparison.
        opened = json.loads(gzip.decompress(raw).decode("utf-8"))
        standing = json.loads(plain.decode("utf-8"))
        opened.pop("served_at")
        standing.pop("served_at")
        self.assertEqual(opened, standing)
        self.assertEqual(opened["presentation"], {"generation": 7})

    def test_gzip_refused_by_quality_travels_plain(self):
        status, headers, raw = self._read_raw(
            {"Accept-Encoding": "gzip;q=0"})
        self.assertEqual(status, 200)
        self.assertIsNone(headers.get("Content-Encoding"))

    def test_a_small_answer_travels_plain_even_when_gzip_is_offered(self):
        # Below compression's floor the framing costs
        # more than the transfer saves: the retired
        # feed's refusal stands at its plain size.
        status, headers, raw = self._read_raw(
            {"Accept-Encoding": "gzip"}, path="/feed")
        self.assertEqual(status, 410)
        self.assertIsNone(headers.get("Content-Encoding"))
        self.assertIn("retired journal", json.loads(
            raw.decode("utf-8"))["error"])


class PublicDocumentComposerTests(unittest.TestCase):
    def test_compose_stores_the_projection_under_its_generation(self):
        # The marks are the layer's record (GR #2580):
        # the composer reads them from the layer at
        # compose time, and the stored projection stands
        # under them.
        marks = PrivacyMarks(["ViraXVespa/GameRight"])
        composer = PublicDocumentComposer()
        stored = []
        with mock.patch.object(
                domainread, "read_layer_marks",
                return_value=(marks, 100.0)), \
                mock.patch.object(
                    domainread, "read_state",
                    return_value=_composition()), \
                mock.patch.object(
                    domainread, "store_public_state",
                    side_effect=lambda db, generation, public:
                        stored.append((generation, public))):
            composer.compose(object(), {"deferred": False})
        self.assertEqual(len(stored), 1)
        generation, public = stored[0]
        self.assertEqual(generation, 7)
        self.assertEqual(public["presentation"], {"generation": 7})
        self.assertEqual(public["state"]["issues"][0]["title"], "")
        self.assertNotIn("body", public["state"]["issues"][0])
        with mock.patch.object(
                domainread, "read_layer_marks",
                return_value=(marks, 100.0)):
            self.assertFalse(composer.marks_changed(object()))

    def test_a_marks_change_reports_changed_after_composition(self):
        standing = [(PrivacyMarks(), 100.0)]
        composer = PublicDocumentComposer()
        with mock.patch.object(
                domainread, "read_layer_marks",
                side_effect=lambda db: standing[0]), \
                mock.patch.object(
                    domainread, "read_state",
                    return_value=_composition()), \
                mock.patch.object(domainread, "store_public_state"):
            composer.compose(object(), {"deferred": False})
        with mock.patch.object(
                domainread, "read_layer_marks",
                side_effect=lambda db: standing[0]):
            self.assertFalse(composer.marks_changed(object()))
            standing[0] = (
                PrivacyMarks(["ViraXVespa/GameRight"]), 200.0)
            self.assertTrue(composer.marks_changed(object()))

    def test_a_second_serve_composes_the_same_censorship(self):
        # GR #2580's specimen in unit form: the composing
        # serve carries nothing into the composition — a
        # second serve stood against the same layer reads
        # the same record and stores the same withheld
        # document the first serve stored.
        marks = PrivacyMarks(["ViraXVespa/GameRight"])
        stored = []
        for _ in range(2):
            composer = PublicDocumentComposer()
            with mock.patch.object(
                    domainread, "read_layer_marks",
                    return_value=(marks, 100.0)), \
                    mock.patch.object(
                        domainread, "read_state",
                        return_value=_composition()), \
                    mock.patch.object(
                        domainread, "store_public_state",
                        side_effect=lambda db, generation, public:
                            stored.append(public)):
                composer.compose(object(), {"deferred": False})
        self.assertEqual(len(stored), 2)
        for public in stored:
            self.assertEqual(
                public["state"]["issues"][0]["title"], "")

    def test_no_record_and_a_standing_document_composes_nothing(self):
        # The refusal at the seam (GR #2580): a document
        # stands and the layer's marks record does not —
        # composing would store an unmarked composition
        # over it, so the composer stores nothing.
        composer = PublicDocumentComposer()
        with mock.patch.object(
                domainread, "read_layer_marks", return_value=None), \
                mock.patch.object(
                    domainread, "read_public_state",
                    return_value={"state": {}}), \
                mock.patch.object(
                    domainread, "read_state",
                    side_effect=AssertionError(
                        "the refusal read the document")), \
                mock.patch.object(
                    domainread, "store_public_state",
                    side_effect=AssertionError(
                        "the refusal stored")):
            composer.compose(object(), {"deferred": False})

    def test_no_record_and_no_document_composes_under_no_marks(self):
        # A fresh layer: no document stands, so there is
        # nothing to un-compose — the first composition
        # proceeds under no marks, titles standing.
        composer = PublicDocumentComposer()
        stored = []
        with mock.patch.object(
                domainread, "read_layer_marks", return_value=None), \
                mock.patch.object(
                    domainread, "read_public_state",
                    return_value=None), \
                mock.patch.object(
                    domainread, "read_state",
                    return_value=_composition()), \
                mock.patch.object(
                    domainread, "store_public_state",
                    side_effect=lambda db, generation, public:
                        stored.append(public)):
            composer.compose(object(), {"deferred": False})
        self.assertEqual(len(stored), 1)
        self.assertEqual(
            stored[0]["state"]["issues"][0]["title"],
            "a standing issue")

    def test_a_deferred_refresh_composes_nothing(self):
        composer = PublicDocumentComposer()
        with mock.patch.object(
                domainread, "read_state",
                side_effect=AssertionError("a deferred cycle read")), \
                mock.patch.object(
                    domainread, "store_public_state",
                    side_effect=AssertionError("a deferred cycle stored")):
            composer.compose(object(), {"deferred": True})
        with mock.patch.object(
                domainread, "read_layer_marks", return_value=None), \
                mock.patch.object(
                    domainread, "read_public_state",
                    return_value=None):
            self.assertTrue(composer.marks_changed(object()))


class _FakeCursor:
    def __init__(self, rows):
        self._rows = rows

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        self.sql = sql

    def fetchall(self):
        return self._rows


class _FakeDb:
    def __init__(self, rows):
        self._rows = rows
        self.closed = False

    def cursor(self, row_factory=None):
        return _FakeCursor(self._rows)

    def close(self):
        self.closed = True


class StateGenerationRouteTests(unittest.TestCase):
    """The serve's generation read, routed through the
    read layer's package surface — the wiring the
    handler specimens' stub domain cannot see, and the
    leg the first deployment's conditional read refused
    on (the export the route stands on)."""

    def _serve(self, db):
        # The read layer's row form imports psycopg
        # when it runs — an environment without the
        # postgres extra cannot stand the route at all,
        # and names that in the suite's standing form.
        try:
            import psycopg  # noqa: F401
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        serve = object.__new__(publish.DomainServe)
        serve._connect = lambda: db
        return serve

    def test_state_generation_reads_the_latest_refresh_row(self):
        db = _FakeDb([{"generation": 22247}])
        self.assertEqual(self._serve(db).state_generation(), 22247)
        self.assertTrue(db.closed)

    def test_state_generation_before_any_composition_is_none(self):
        db = _FakeDb([])
        self.assertIsNone(self._serve(db).state_generation())
        self.assertTrue(db.closed)


if __name__ == "__main__":
    unittest.main()
