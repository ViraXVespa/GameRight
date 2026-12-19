"""The SQL state view (GR #1260, the re-form): the standing
state computed at the journal as an SQL view on the Postgres
backend, held to the event fold's output on the same corpus.

The Author's direction (2026-12-18 19:58 CST, on #1260's
face): "You should have an SQL view that gets everything it
needs as the first call." So on the Postgres backend — the
deployment's — the state the page consumes is computed by
one query at the journal (stateview.py's signal_state view
and its functions) and served as the endpoint's first call;
statefold remains the fixture's judge and the serving form
on the local backends. This suite is the parity gate for
that form: the view's record and the fold's record, over
the fit suite's own parity corpus, must agree field by
field — subjects, triggers, counts, figures, and both
series — and the cursor subjects the patch diffs must
agree likewise. A divergence fails here, loudly, instead
of drifting.

The corpus builders are the fit suite's own (tests/
test_signaling_fit.py's parity_feed / parity_day_feed),
lifted from that file's AST so the two gates read one
corpus without importing the browser suite.

The canonical-identity specimen (GR #1282) stands apart
from parity by design: a seat the desk's emissions name by
its short id and the reader observes under its full UUID
is one worker in the view — the records join on the
canonical id, and a finished landing on the short record
dissolves the seat. The fold carries no such join; the
cure's home is the view, and this specimen is its proof.

The server class stands only where
``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable server
the run may create a scratch database on; elsewhere it
skips with the reason named, in the standing discipline
of the Postgres journal store's own suite.
"""

from __future__ import annotations

import ast
import dataclasses
import json
import os
import sys
import time
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import Event  # noqa: E402
from gameright.signal.journal_postgres import PostgresJournal  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
_FIT_FILE = (Path(__file__).resolve().parents[3]
             / "tests" / "test_signaling_fit.py")


def _corpus_builders():
    """The fit suite's parity corpus builders, lifted from
    its AST: the same fixture journal, read by both gates."""
    tree = ast.parse(_FIT_FILE.read_text(encoding="utf-8"))
    wanted = {"parity_feed", "parity_day_feed"}
    nodes = [n for n in tree.body
             if isinstance(n, ast.FunctionDef) and n.name in wanted]
    if {n.name for n in nodes} != wanted:
        raise AssertionError(
            "the fit suite's parity corpus builders moved — "
            "this gate reads them from tests/test_signaling_fit.py")
    module = ast.Module(body=nodes, type_ignores=[])
    namespace = {"time": time}
    exec(compile(module, str(_FIT_FILE), "exec"), namespace)
    return namespace["parity_feed"], namespace["parity_day_feed"]


class StateViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands "
                "for this proof (board CI carries none; see #1091 "
                "for the standing witness)"
            )
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                    autocommit=True)
            maint.execute("SELECT 1")
            maint.close()
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        cls._maint_dsn = dsn
        cls._conninfo = conninfo

    def setUp(self):
        self._scratches = []
        self._fresh_journal()

    def _fresh_journal(self):
        """A clean scratch database and journal: every
        corpus reads a journal holding only its own events,
        as the fold reads only its own pairs."""
        import psycopg

        scratch = f"gr_sig_view_{uuid.uuid4().hex[:12]}"
        maint = psycopg.connect(self._maint_dsn, connect_timeout=5,
                                autocommit=True)
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(
            psycopg.sql.Identifier(scratch)))
        maint.close()
        self._scratches.append(scratch)
        self.dsn = self._conninfo.make_conninfo(
            self._maint_dsn, dbname=scratch)
        self.journal = PostgresJournal(self.dsn)
        self.db = psycopg.connect(self.dsn, autocommit=True)

    def tearDown(self):
        import psycopg

        self.db.close()
        maint = psycopg.connect(self._maint_dsn, connect_timeout=5,
                                autocommit=True)
        for scratch in self._scratches:
            maint.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = %s", (scratch,))
            drop = psycopg.sql.SQL("DROP DATABASE {}")
            maint.execute(drop.format(
                psycopg.sql.Identifier(scratch)))
        maint.close()

    # -- the corpus, loaded ----------------------------------
    def _load(self, feed) -> tuple[list, float]:
        pairs = []
        for e in feed["events"]:
            # The store's repo column stands not-null; the
            # publisher's own defaults name it "" where an
            # envelope omits it, and every derivation reads
            # the two forms alike.
            event = dataclasses.replace(
                Event.from_dict(e), repo=Event.from_dict(e).repo or "")
            result = self.journal.append(event)
            pairs.append((result.seq, event))
        return pairs, feed["served_at"]

    def _samples(self, now: float):
        samples = [(now - 3600, 1), (now, 1)]
        for at, viewers in samples:
            self.journal.note_viewer_sample(at, viewers, 0.0)
        return samples

    def _view_record(self, head: int, now: float, samples) -> dict:
        samples_json = json.dumps(
            [{"at": at, "viewers": v} for at, v in samples])
        row = self.db.execute(
            "SELECT signal_record(%s, %s, %s, %s::jsonb)",
            (head, now - 86400.0, now, samples_json)).fetchone()
        return row[0]

    # -- the gate ---------------------------------------------
    def test_view_record_matches_the_fold_on_the_parity_corpus(self):
        for builder in _corpus_builders():
            with self.subTest(corpus=builder.__name__):
                self._fresh_journal()
                feed = builder()
                pairs, now = self._load(feed)
                samples = self._samples(now)
                head = pairs[-1][0]
                fold_record = statefold.build_record(
                    pairs, now=now, samples=samples)
                view_record = self._view_record(head, now, samples)
                self.assertEqual(
                    fold_record, view_record,
                    f"the view and the fold disagree over "
                    f"{builder.__name__}")
                # The view itself: the head and the standing
                # sections, read in one statement.
                latest, record = self.journal.state_record(now)
                self.assertEqual(latest, head)
                for section in ("items", "workers", "desks", "gpu",
                                "triggers", "counts", "windowEvents"):
                    self.assertEqual(
                        fold_record[section], record[section],
                        f"signal_state's {section} disagrees over "
                        f"{builder.__name__}")

    def test_cursor_subjects_match_the_fold(self):
        builder = _corpus_builders()[0]
        feed = builder()
        pairs, now = self._load(feed)
        cursor = pairs[9][0]
        old = statefold.build_record(
            [p for p in pairs if p[0] <= cursor],
            now=now, samples=[], subjects_only=True)
        subjects = self.journal.state_subjects(cursor, now - 86400.0)
        for section in ("items", "workers", "desks", "gpu",
                        "triggers"):
            self.assertEqual(
                old[section], subjects[section],
                f"the cursor subjects' {section} disagrees")
        # And the patch the endpoint would serve from them is
        # the fold's own patch.
        _latest, record = self.journal.state_record(now)
        self.assertEqual(
            statefold.diff_records(old, record),
            statefold.diff_records(subjects, record))

    def test_long_series_and_point_counts_match_the_fold(self):
        builder = _corpus_builders()[0]
        feed = builder()
        pairs, now = self._load(feed)
        samples = self._samples(now)
        head = pairs[-1][0]
        since = now - 86400.0
        floor = since - 3600.0
        ordered = statefold.order_events(pairs)
        self.assertEqual(
            statefold.long_series(ordered, now * 1000.0, samples),
            self.journal.state_long_series(head, since, now, floor))
        at = now - 4500.0
        self.assertEqual(
            statefold.point_counts(ordered, at * 1000.0),
            self.journal.state_counts_at(head, since, at, floor))

    def test_the_endpoint_serves_the_view_as_its_first_call(self):
        # The route itself, over the Postgres journal: the
        # full answer's state is the view's record (equal to
        # the fold's, at the answer's own served moment), and
        # a patch from a cursor carries the fold's own diff.
        import tempfile
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer

        from gameright.signal.publish import make_handler
        from gameright.signal.tokens import TokenStore

        builder = _corpus_builders()[0]
        feed = builder()
        pairs, _now = self._load(feed)
        tmpdir = tempfile.TemporaryDirectory()
        tokens = TokenStore(Path(tmpdir.name) / "tokens.json")
        tokens.issue("reader")
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, "hook-secret"))
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever,
                         daemon=True).start()
        try:
            def get(path):
                with urllib.request.urlopen(
                        f"http://127.0.0.1:{port}{path}",
                        timeout=30) as r:
                    return json.loads(r.read())

            payload = get("/state")
            served_at = payload["served_at"]
            samples = self.journal.state_samples(
                served_at - 86400.0 - 3600.0)
            fold_record = statefold.build_record(
                pairs, now=served_at, samples=samples)
            self.assertEqual(payload["latest"], pairs[-1][0])
            self.assertEqual(payload["state"], fold_record)
            cursor = pairs[9][0]
            old = statefold.build_record(
                [p for p in pairs if p[0] <= cursor],
                now=served_at, samples=[], subjects_only=True)
            patch = get(f"/state?from_seq={cursor}")
            self.assertTrue(patch["patch"])
            subjects, removals = statefold.diff_records(
                old, fold_record)
            self.assertEqual(patch["subjects"], subjects)
            self.assertEqual(patch["removals"], removals)
            self.assertEqual(patch["counts"], fold_record["counts"])
        finally:
            server.shutdown()
            tmpdir.cleanup()

    def test_canonical_worker_identity_joins_a_seats_two_forms(self):
        # GR #1282: the desk's emissions carry the seat's
        # started and finished under its short id; the
        # reader's observed record stands under the full
        # UUID, the short form's own prefix-completion. The
        # view joins the seat's records on the canonical id:
        # one worker stands, and the finished dissolves it.
        now = int(time.time())
        full = "87f7f037-0000-4000-8000-0000000000ab"

        def ev(seq, type_, ago, **fields):
            base = {
                "event_id": f"canon-{seq}", "type": type_,
                "occurred_at": now - ago, "observed_at": now - ago,
                "provenance": "reported",
                "source_key": f"canon:{seq}", "source_hash": "",
                "ingress": "script-reader", "sub_contact": "GameRight",
                "worker": None, "refs": {}, "summary": type_,
                "repo": None, "seq": seq,
            }
            base.update(fields)
            return base

        events = [
            ev(1, "worker started", 3000, worker="87f7f037",
               refs={"issue_ref": "GameRight#1227"},
               summary="worker started"),
            ev(2, "worker started", 2900, worker=full,
               provenance="observed", ingress="activity-poller",
               refs={"issue_ref": "GameRight#1227"},
               summary="worker started"),
            ev(3, "worker activity", 2000, worker=full,
               provenance="observed", ingress="activity-poller",
               summary="Proving the prove build"),
            ev(4, "worker finished", 1000, worker="87f7f037",
               refs={"issue_ref": "GameRight#1227"},
               summary="worker finished"),
        ]
        for e in events:
            raw = Event.from_dict(e)
            self.journal.append(
                dataclasses.replace(raw, repo=raw.repo or ""))
        _latest, record = self.journal.state_record(now)
        workers = record["workers"]
        self.assertEqual(list(workers), ["GameRight|87f7f037"],
                         "the seat stands twice in the view")
        seat = workers["GameRight|87f7f037"]
        self.assertFalse(seat["open"],
                         "the joined seat stands open over its "
                         "finished")
        self.assertEqual(record["counts"]["workers"], 0)


if __name__ == "__main__":
    unittest.main()
