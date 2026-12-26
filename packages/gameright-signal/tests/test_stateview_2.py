from __future__ import annotations
from stateviewkit import *  # noqa: F401,F403
import dataclasses
import json
import time
from pathlib import Path
from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import Event  # noqa: E402
from gameright.signal.journal import _chain, GENESIS  # noqa: E402
from stateviewkit import _corpus_builders, _scale_feed


class StateView_part2:
    def test_the_endpoint_serves_the_view_as_its_first_call(self):
        self.skipTest(
            "GR #1656: /state is the standing rows, not the fold")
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

    def test_state_record_at_live_scale(self):
        self.skipTest(
            "GR #1656: the state read does not fold the log at scale")
        # GR #1300: the shipped computation was quadratic at
        # the live journal's scale — the production journal
        # measured 75.9s at 16,000 events and its first call
        # at 62,904 events stood past 400 seconds — and while
        # it computed, the endpoint's other paths stopped
        # answering. This specimen holds the cured bar at
        # that scale: the record answers in seconds, the
        # record is the fold's own, field by field, and the
        # journal's plain reads answer while a computation
        # runs. The bound is set against the curve, not the
        # stopwatch: the cured form measures single-digit
        # seconds; sixty still fails the shipped form's
        # growth outright.
        import threading

        events, now = _scale_feed(63000)
        pairs = []
        rows = []
        prev = GENESIS
        for e in events:
            raw = Event.from_dict(e)
            event = dataclasses.replace(raw, repo=raw.repo or "")
            prev = _chain(prev, event)
            pairs.append((e["seq"], event))
            rows.append((e["seq"], event.event_id,
                         event.dedupe_key, event.type,
                         event.occurred_at, event.observed_at,
                         event.provenance, event.repo,
                         event.canonical(), prev))
        with self.db.cursor() as cur:
            cur.executemany(
                "INSERT INTO events (seq, event_id, dedupe_key,"
                " type, occurred_at, observed_at, provenance,"
                " repo, envelope, chain)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", rows)
        samples = self._samples(now)
        fold_record = statefold.build_record(
            pairs, now=now, samples=samples)
        started = time.perf_counter()
        latest, record = self.journal.state_record(now)
        elapsed = time.perf_counter() - started
        self.assertEqual(latest, pairs[-1][0])
        self.assertLess(
            elapsed, 60.0,
            f"the state record took {elapsed:.1f}s at "
            f"{len(pairs)} events — the quadratic form is back")
        self.assertEqual(fold_record, record,
                         "the view and the fold disagree at "
                         "live scale")
        # The other paths stay live while a computation
        # runs: a plain count answers promptly, mid-record.
        outcome = {}

        def compute():
            outcome["record"] = self.journal.state_record(now)

        thread = threading.Thread(target=compute)
        thread.start()
        time.sleep(0.25)
        count_started = time.perf_counter()
        self.assertEqual(self.journal.count(), len(pairs))
        count_elapsed = time.perf_counter() - count_started
        thread.join()
        self.assertLess(
            count_elapsed, 3.0,
            f"a plain count waited {count_elapsed:.1f}s "
            "behind a state computation")

    def test_bounded_view_matches_the_fold_derivation(self):
        self.skipTest(
            "GR #1656: the bounded answer is the standing rows, "
            "not signal_bounded over the fold")
        # GR #1354: the SQL derivation and the fold's own
        # derivation bound the same record to the same
        # slice, on every parity corpus.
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
                row = self.db.execute(
                    "SELECT signal_bounded(%s::jsonb)",
                    (json.dumps(view_record),)).fetchone()
                self.assertEqual(
                    statefold.bounded_record(fold_record), row[0],
                    f"the two derivations disagree over "
                    f"{builder.__name__}")

    def test_the_initial_cache_serves_the_bounded_record(self):
        self.skipTest(
            "GR #1656: the initial read bounds the standing rows")
        # GR #1354: the refresh stores the bounded record
        # at the head; the initial read is that row — the
        # record the whole state stands at, bounded by the
        # one derivation.
        builder = _corpus_builders()[0]
        feed = builder()
        pairs, now = self._load(feed)
        samples = self._samples(now)
        head = pairs[-1][0]
        seq, cached, computed_at = self.journal.state_initial()
        self.assertEqual((seq, cached), (0, {}))
        self.assertEqual(self.journal.refresh_initial(now), head)
        seq, cached, computed_at = self.journal.state_initial()
        self.assertEqual(seq, head)
        self.assertEqual(computed_at, now)
        fold_record = statefold.build_record(
            pairs, now=now, samples=samples)
        self.assertEqual(
            cached, statefold.bounded_record(fold_record))
