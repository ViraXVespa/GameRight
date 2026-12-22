"""The state route (GR #1260): the state form's contract
over HTTP — the full record, the patch since a cursor and
its reset, the long series as points only, the point read —
and the size class of the first answer against the feed's
whole-window answer on the same journal.

The suite in unittest form — CI's suites run unittest
discovery in a plain interpreter, the house's standing form.
"""

from __future__ import annotations

import copy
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


def apply_patch_answer(held, patch):
    """The page's applyPatchAnswer, mirrored: the merged
    sections upserted and removed per key, the replaced
    sections and aggregates taken whole."""
    held = copy.deepcopy(held)
    subjects = patch.get("subjects") or {}
    removals = patch.get("removals") or {}
    for section in ("items", "workers", "desks"):
        for key, value in (subjects.get(section) or {}).items():
            held[section][key] = value
        for key in removals.get(section) or []:
            held[section].pop(key, None)
    if subjects.get("gpu"):
        held["gpu"] = subjects["gpu"]
    if subjects.get("triggers"):
        held["triggers"] = subjects["triggers"]
    held["figures"] = patch["figures"]
    held["counts"] = patch["counts"]
    held["windowEvents"] = patch["windowEvents"]
    if patch.get("journal"):
        held["journal"] = patch["journal"]
    return held


class PatchAccumulationTests(unittest.TestCase):
    """GR #1696's staged read-back, at phone scale: a
    client that starts from the bounded first slice and
    accumulates only patches reproduces the bounded
    record at the head exactly — counts and present set
    — while each patch stays proportional to its window
    against a projection holding a long closed history
    the whole-set form re-shipped on every poll."""

    DESK = "GameRight desk"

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
        base = NOW - 3000
        # The closed history: forty workers that started
        # and finished before the reader arrived. Their
        # rows stand in the projection; none stands in
        # the present set.
        for i in range(40):
            self.journal.append(event(
                f"h{i}-start", "worker.started", base + 2 * i,
                worker=f"h{i}", sub_contact=self.DESK,
                refs={"issue_ref": f"GameRight#{1600 + i}"},
                summary="worker started"))
            self.journal.append(event(
                f"h{i}-finish", "worker.finished", base + 2 * i + 1,
                worker=f"h{i}", sub_contact=self.DESK,
                refs={"issue_ref": f"GameRight#{1600 + i}"},
                summary="worker finished"))
        self.journal.append(event(
            "s1", "worker.started", NOW - 600, worker="w1",
            sub_contact=self.DESK,
            refs={"issue_ref": "GameRight#1701"},
            summary="worker started", line="Holding the first item"))
        self.journal.append(event(
            "s2", "worker.started", NOW - 590, worker="w2",
            sub_contact=self.DESK,
            refs={"issue_ref": "GameRight#1702"},
            summary="worker started", line="Holding the second item"))

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get(self, path):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}{path}", timeout=30) as r:
            body = r.read()
        return body, json.loads(body)

    def test_patches_accumulate_to_the_bounded_record(self):
        _, initial = self.get("/state?initial=1")
        held = initial["state"]
        cursor = initial["latest"]
        self.assertEqual(set(held["workers"]),
                         {f"{self.DESK}|w1", f"{self.DESK}|w2"})

        # Window one: w1 finishes, keyed to its item.
        self.journal.append(event(
            "s3", "worker.finished", NOW - 60, worker="w1",
            sub_contact=self.DESK,
            refs={"issue_ref": "GameRight#1701"},
            summary="worker finished"))
        patch_body, patch = self.get(f"/state?from_seq={cursor}")
        self.assertTrue(patch["patch"])
        # The window's whole account: the finished worker
        # and its item leave by removal; the desk whose
        # record changed is the only subject.
        self.assertEqual(patch["removals"], {
            "workers": [f"{self.DESK}|w1"],
            "items": ["GameRight#1701"],
        })
        self.assertEqual(set(patch["subjects"]), {"desks"})
        self.assertEqual(list(patch["subjects"]["desks"]), [self.DESK])
        # The phone-scale measure: against the whole held
        # set the pre-cure form shipped under this label —
        # the projection's full sections at the same head.
        _head, full = self.journal.standing_record(time.time())
        whole_set = len(json.dumps({
            "items": full["items"], "workers": full["workers"],
            "desks": full["desks"], "gpu": full["gpu"],
            "triggers": full["triggers"]}).encode("utf-8"))
        self.assertLess(len(patch_body), whole_set // 4,
                        f"patch {len(patch_body)} vs whole set {whole_set}")
        held = apply_patch_answer(held, patch)
        cursor = patch["to"]
        _, fresh = self.get("/state")
        self.assertEqual(held, fresh["state"])

        # Window two: a new worker starts on a new item.
        self.journal.append(event(
            "s4", "worker.started", NOW - 30, worker="w3",
            sub_contact=self.DESK,
            refs={"issue_ref": "GameRight#1703"},
            summary="worker started", line="Holding the third item"))
        _, patch = self.get(f"/state?from_seq={cursor}")
        self.assertTrue(patch["patch"])
        self.assertEqual(patch["removals"], {})
        self.assertEqual(set(patch["subjects"]["workers"]),
                         {f"{self.DESK}|w3"})
        self.assertEqual(set(patch["subjects"]["items"]),
                         {"GameRight#1703"})
        self.assertEqual(list(patch["subjects"]["desks"]), [self.DESK])
        held = apply_patch_answer(held, patch)
        _, fresh = self.get("/state")
        self.assertEqual(held, fresh["state"])
        self.assertEqual(held["counts"]["workers"], 2)


class PostgresPatchAccumulationTests(unittest.TestCase):
    """The same read-back over the deployment's backend,
    gated the standing way: no DSN, no proof — board CI
    carries none; the witness stands where a server is
    named (GAMERIGHT_TEST_POSTGRES_DSN), on a scratch
    database the class creates and drops."""

    DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"

    @classmethod
    def setUpClass(cls):
        import os
        import uuid

        dsn = os.environ.get(cls.DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{cls.DSN_ENV} is not set — no Postgres server stands "
                "for this proof (board CI carries none)")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        cls._scratch = f"gr_sig_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def _fresh(self):
        import psycopg

        from gameright.signal.journal_postgres import PostgresJournal

        conn = psycopg.connect(self.dsn, autocommit=True)
        conn.execute(
            "DROP TABLE IF EXISTS events, standing_workers,"
            " standing_items, standing_desks, standing_triggers,"
            " standing_kinds, standing_samples,"
            " standing_figure_hits, standing_gpu, journal_census,"
            " standing_prime, viewer_samples CASCADE")
        conn.close()
        return PostgresJournal(self.dsn)

    def test_the_patch_removes_the_finished_over_postgres(self):
        journal = self._fresh()
        tmp = tempfile.TemporaryDirectory()
        tokens = TokenStore(Path(tmp.name) / "tokens.json")
        tokens.issue("reader")
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(journal, tokens, "hook-secret"))
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            journal.append(event(
                "p1", "worker.started", NOW - 120, worker="w1",
                sub_contact="GameRight desk",
                refs={"issue_ref": "GameRight#1696"},
                summary="worker started", line="On the rows"))

            def get(path):
                with urllib.request.urlopen(
                        f"http://127.0.0.1:{port}{path}", timeout=30) as r:
                    return json.loads(r.read())

            held = get("/state?initial=1")["state"]
            self.assertEqual(set(held["workers"]),
                             {"GameRight desk|w1"})
            journal.append(event(
                "p2", "worker.finished", NOW - 60, worker="w1",
                sub_contact="GameRight desk",
                refs={"issue_ref": "GameRight#1696"},
                summary="worker finished"))
            patch = get("/state?from_seq=1")
            self.assertTrue(patch["patch"])
            self.assertEqual(patch["removals"], {
                "workers": ["GameRight desk|w1"],
                "items": ["GameRight#1696"],
            })
            held = apply_patch_answer(held, patch)
            self.assertEqual(held, get("/state")["state"])
            self.assertEqual(held["counts"]["workers"], 0)
        finally:
            server.shutdown()
            journal.close()
            tmp.cleanup()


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
