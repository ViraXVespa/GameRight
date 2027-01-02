"""The public /state read is the page's bindings (GR #2776)."""

from __future__ import annotations

import copy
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
    LayerMarksWatch)
from gameright.signal.publish.page_shape import withhold_marked_titles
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


class _Domain:
    def __init__(self, document):
        self.document = document
        self.page_rows = None
        self.samples = 0
        self.access = []
        self.read_state_calls = 0
        self.read_page_state_calls = 0

    def state_generation(self):
        return self.document["presentation"].get("generation")

    def read_state(self):
        self.read_state_calls += 1
        return self.document

    def read_page_state(self):
        # The page's state in the bindings' form
        # (GR #2776): each member the rows of the view
        # its picture binds, in the view's own shape —
        # the worker and issue rows of the prepared
        # document above, carried in the bindings'
        # columns, and the figures as their rows. No
        # member stands here that no view carries.
        self.read_page_state_calls += 1
        generation = self.document["presentation"].get("generation")
        if generation is None:
            return {"state": {}, "presentation": {"generation": None}}
        if self.page_rows is not None:
            return {
                "state": copy.deepcopy(self.page_rows),
                "presentation": {"generation": generation},
            }
        state = self.document["state"]
        issue = state["issues"][0]
        return {
            "state": {
                "workers": copy.deepcopy(state["workers"]),
                "issues": [{
                    key: value for key, value in issue.items()
                    if key != "body"
                }],
                "pull_requests": [],
                "flag_stops": [],
                "triggers": [],
                "queue": [{
                    "id": 4, "queue": "gpu", "state": "queued",
                }],
                "work_records": [],
                "conditions": [],
                "condition_kinds": [],
                "corrections": [],
                "correction_kinds": [],
                "figures": [{"flag": "header", "hits": 1}],
                "extents": {"workers": len(state["workers"])},
            },
            "presentation": {"generation": generation},
        }

    def layer_marks(self):
        return PrivacyMarks([]), 100.0

    def livestream_open_since(self):
        # The stub's world carries no livestream
        # period (GR #3212): the serve's derivation
        # from the record, stood in for — no period
        # stands open, so no start stands.
        return None

    def read_texts(self):
        # With no period standing open the serve's
        # texts read carries nothing and the answer
        # stands without the member (GR #3212).
        return None

    def read_series(self, served_at):
        return {"pts": [{"served_at": served_at, "desks": 1}]}

    def note_sample(self, served_at, watching, document):
        self.samples += 1

    def note_access(self, surface, route, detail=""):
        # The serve's access record (GR #2760): the
        # double records the call as it records the
        # sample — the surface's method, stood in for.
        self.access.append((surface, route, detail))


class MarksPassTests(unittest.TestCase):
    """The one pass page_shape still carries (GR #2776):
    the privacy marks over an answer's rows — it picks
    no field and filters no row."""

    def test_marked_titles_are_withheld_in_place(self):
        state = {
            "issues": [{
                "id": 2301, "state": "open",
                "title": "a standing issue",
                "repo_owner": "ViraXVespa", "repo_name": "GameRight",
                "number": 2301,
            }],
            "pull_requests": [{
                "title": "an open pull request",
                "repo_owner": "ViraXVespa", "repo_name": "isekai-time",
                "number": 7,
            }],
            "workers": [{"name": "seat-1"}],
        }
        withhold_marked_titles(
            state, PrivacyMarks(["ViraXVespa/GameRight"]))
        self.assertEqual(state["issues"][0]["title"], "")
        self.assertEqual(state["issues"][0]["number"], 2301)
        self.assertEqual(
            state["pull_requests"][0]["title"],
            "an open pull request")
        self.assertEqual(state["workers"], [{"name": "seat-1"}])

    def test_no_marks_leaves_every_title_whole(self):
        state = {"issues": [{
            "title": "a standing issue",
            "repo_owner": "ViraXVespa", "repo_name": "GameRight",
        }]}
        withhold_marked_titles(state, PrivacyMarks([]))
        self.assertEqual(
            state["issues"][0]["title"], "a standing issue")

    def test_a_non_dict_state_is_left_alone(self):
        self.assertIsNone(withhold_marked_titles(
            None, PrivacyMarks(["ViraXVespa/GameRight"])))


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
        # The bindings' members stand in their own
        # names (GR #2776): the queue at the top, the
        # figures as their rows, the extent as the
        # extent view's row — no resources member and
        # no composed document anywhere on the path.
        self.assertNotIn("resources", body["state"])
        self.assertEqual(body["state"]["queue"], [
            {"id": 4, "queue": "gpu", "state": "queued"}])
        self.assertEqual(body["state"]["figures"], [
            {"flag": "header", "hits": 1}])
        self.assertEqual(body["state"]["extents"], {"workers": 1})
        # The worker row's kind stands in the page shape
        # (GR #2669): the layer's desk fact, which the
        # page's Desks figure reads — carried deliberately,
        # where the credentialed read carries it beside
        # the panels the public shape withholds.
        self.assertEqual(body["state"]["workers"][0]["kind"], "seat")
        self.assertNotIn("body", body["state"]["issues"][0])
        self.assertEqual(self.domain.samples, 1)

    def test_the_public_read_filters_nothing_itself(self):
        # The bounds stand in the views' definitions,
        # not on the read's path (GR #2776): the rows
        # the bindings return travel to the answer
        # untouched — a stale worker row and a closed
        # issue row the views would not return pass
        # through whole, because no Python on this
        # path picks a field or filters a row.
        rows = {
            "workers": [{
                "id": 3, "name": "gr-stale-seat", "kind": "seat",
                "standing": "open", "parent_id": 1,
                "desk_name": "GameRight", "stale": True,
            }],
            "issues": [{
                "id": 13, "number": 103, "state": "closed",
                "title": "a closed unclaimed issue",
                "repo_owner": "ViraXVespa", "repo_name": "GameRight",
            }],
            "extents": {"workers": 6},
        }
        self.domain.page_rows = rows
        status, body = self._read()
        self.assertEqual(status, 200)
        self.assertEqual(body["state"], rows)

    def test_a_bad_token_is_the_page_shape(self):
        status, body = self._read({"Authorization": "Bearer nope"})
        self.assertEqual(status, 200)
        self.assertEqual(body["presentation"], {"generation": 7})
        self.assertNotIn("wake_entries", body["state"])

    def test_the_token_bearing_read_takes_the_one_bindings_answer(self):
        # Step 6e (GR #2993): one /state answer — the
        # credential changes what a reader's standing
        # admits, never the answer's shape. The token
        # leg takes the same bindings the public leg
        # takes: the figures as their rows, no wake
        # member and no resources member in the state,
        # and the bindings' issue rows carry no body.
        status, body = self._read(self.signed)
        self.assertEqual(status, 200)
        self.assertEqual(body["state"]["issues"][0]["title"], "a standing issue")
        self.assertEqual(body["state"]["figures"], [
            {"flag": "header", "hits": 1}])
        self.assertNotIn("wake_entries", body["state"])
        self.assertNotIn("resources", body["state"])
        self.assertNotIn("body", body["state"]["issues"][0])
        self.assertEqual(body["presentation"], {"generation": 7})
        self.assertIn("series", body)
        self.assertIn("viewers", body)
        self.assertIn("served_at", body)
        self.assertEqual(body["state"]["workers"][0]["kind"], "seat")

    def test_not_ready_answers_before_either_shape(self):
        self.domain.document = {"presentation": {"generation": None}, "state": {}}
        status, body = self._read()
        self.assertEqual(status, 503)
        self.assertIn(
            "the layer carries no movement yet"
            " — nothing stands to read on this layer",
            body["error"])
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
        # holds answers 304 — no body, and no state was
        # fetched for it (the read count and the sample
        # count stand where the unconditional read left
        # them).
        status, body = self._read()
        self.assertEqual(status, 200)
        self.assertEqual(self.domain.read_state_calls, 0)
        self.assertEqual(self.domain.read_page_state_calls, 1)
        self.assertEqual(self.domain.samples, 1)
        status, headers, raw = self._read_raw(
            {"If-None-Match": 'W/"7"'})
        self.assertEqual(status, 304)
        self.assertEqual(raw, b"")
        self.assertEqual(headers.get("ETag"), 'W/"7"')
        self.assertEqual(self.domain.read_state_calls, 0)
        self.assertEqual(self.domain.read_page_state_calls, 1)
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
        self.assertEqual(self.domain.read_page_state_calls, 1)

    def test_the_public_read_never_fetches_the_prepared_document(self):
        # GR #2776: the public leg reads the bindings —
        # a read of the prepared document that refuses
        # outright cannot touch the public answer.
        def refuse():
            raise AssertionError("the composed document was fetched")
        self.domain.read_state = refuse
        status, body = self._read()
        self.assertEqual(status, 200)
        self.assertEqual(body["presentation"], {"generation": 7})
        self.assertEqual(self.domain.read_page_state_calls, 1)
        self.assertEqual(self.domain.samples, 1)

    def test_a_conditional_read_before_any_movement_is_not_ready(self):
        self.domain.document = {"presentation": {"generation": None}, "state": {}}
        status, headers, raw = self._read_raw(
            {"If-None-Match": 'W/"7"'})
        self.assertEqual(status, 503)
        self.assertIn(
            "the layer carries no movement yet"
            " — nothing stands to read on this layer",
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
        # The series points carry their read's moment
        # too (the stub's form of the sibling read):
        # the same standing outside the comparison.
        for document in (opened, standing):
            for point in document["series"]["pts"]:
                point.pop("served_at", None)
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


class LayerMarksWatchTests(unittest.TestCase):
    """The refresher loop's marks watch (GR #2580,
    carried to the read by GR #2776): the generation
    notice the retired composer carried — a record's
    movement marks a refresh, so the pages holding
    the standing generation re-read under the new
    record."""

    def test_a_records_movement_marks_a_refresh(self):
        standing = [(PrivacyMarks(), 100.0)]
        watch = LayerMarksWatch()
        with mock.patch.object(
                domainread, "read_layer_marks",
                side_effect=lambda db: standing[0]):
            # The first sighting stands the watch
            # under the record; it fires on nothing.
            self.assertFalse(watch.changed(object()))
            self.assertFalse(watch.changed(object()))
            standing[0] = (
                PrivacyMarks(["ViraXVespa/GameRight"]), 200.0)
            self.assertTrue(watch.changed(object()))
            self.assertFalse(watch.changed(object()))

    def test_no_record_marks_nothing(self):
        watch = LayerMarksWatch()
        with mock.patch.object(
                domainread, "read_layer_marks", return_value=None):
            self.assertFalse(watch.changed(object()))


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

    def test_state_generation_reads_the_latest_movement_moment(self):
        # Since Step 6e (GR #2993) the generation is
        # the layer's latest movement moment, carried
        # as its ISO text — no refresh row's counter
        # stands to read.
        from datetime import datetime, timezone

        moment = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)
        db = _FakeDb([{"moment": moment}])
        self.assertEqual(
            self._serve(db).state_generation(),
            "2026-12-31T12:00:00+00:00")
        self.assertTrue(db.closed)

    def test_state_generation_before_any_movement_is_none(self):
        db = _FakeDb([])
        self.assertIsNone(self._serve(db).state_generation())
        self.assertTrue(db.closed)


if __name__ == "__main__":
    unittest.main()
