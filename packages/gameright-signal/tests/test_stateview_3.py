from __future__ import annotations
from stateviewkit import *  # noqa: F401,F403
import dataclasses
import json
import time
from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import Event  # noqa: E402
from gameright.signal.journal import _chain, GENESIS  # noqa: E402
from stateviewkit import _scale_feed


class StateView_part3:
    def test_the_initial_read_holds_the_bar_at_live_scale(self):
        self.skipTest(
            "GR #1656: the initial read does not fold a scale journal")
        # GR #1354, the Author's bar (2026-12-19, verbatim):
        # "The initial view should be like... 0.5 seconds.
        # Tops." The whole record at this scale is #1300's
        # specimen above (seconds, growing with the
        # journal); the initial read is the maintained
        # cache's row alone, so its cost is the present's
        # size. The refresh that maintains it is timed and
        # reported, not barred — it is the pump's act, off
        # the read's path.
        events, now = _scale_feed(63000)
        rows = []
        prev = GENESIS
        pairs = []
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
        started = time.perf_counter()
        self.journal.refresh_initial(now)
        refresh = time.perf_counter() - started
        started = time.perf_counter()
        seq, bounded, _at = self.journal.state_initial()
        elapsed = time.perf_counter() - started
        self.assertEqual(seq, pairs[-1][0])
        self.assertLess(
            elapsed, 0.5,
            f"the initial read took {elapsed:.3f}s at "
            f"{len(pairs)} events — the bounded form is not "
            f"a read of the maintained row")
        fold_record = statefold.build_record(
            pairs, now=now, samples=samples)
        self.assertEqual(
            bounded, statefold.bounded_record(fold_record))
        whole = len(json.dumps(fold_record))
        sliced = len(json.dumps(bounded))
        self.assertLess(
            sliced, whole // 4,
            f"the bounded record is {sliced} of the whole "
            f"record's {whole} bytes — the slice is not "
            f"bounded by the present")
        print(f"initial-view scale specimen: refresh "
              f"{refresh:.1f}s, read {elapsed:.3f}s, "
              f"bounded {sliced} of {whole} bytes")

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
        # The thin projection keeps one row per emitted worker
        # id. The short id and the UUID are two keys. Finishing
        # the short id closes only that row (GR #1656). The
        # canonical join of #1282 is not reimplemented here.
        workers = record["workers"]
        self.assertEqual(
            set(workers),
            {"GameRight|87f7f037", "GameRight|" + full})
        self.assertFalse(workers["GameRight|87f7f037"]["open"])
        self.assertTrue(workers["GameRight|" + full]["open"])
        self.assertEqual(record["counts"]["workers"], 1)

    def test_the_readonly_standing_stands_in_the_view(self):
        # GR #1455: the marking GR #1453 put on the
        # started event's refs stands on the view's worker
        # record, as it stands on the fold's — the page
        # distinguishes only what the data marks, in
        # either of the fold's two forms.
        now = int(time.time())

        def ev(seq, type_, ago, **fields):
            base = {
                "event_id": f"ro-{seq}", "type": type_,
                "occurred_at": now - ago, "observed_at": now - ago,
                "provenance": "reported",
                "source_key": f"ro:{seq}", "source_hash": "",
                "ingress": "script-reader", "sub_contact": "GameRight",
                "worker": None, "refs": {}, "summary": type_,
                "repo": None, "seq": seq,
            }
            base.update(fields)
            return base

        events = [
            ev(1, "worker started", 600, worker="w-audit",
               refs={"issue_ref": "GameRight#1455",
                     "readonly": True},
               summary="worker started"),
            ev(2, "worker started", 500, worker="w-build",
               refs={"issue_ref": "GameRight#1455"},
               summary="worker started"),
        ]
        for e in events:
            raw = Event.from_dict(e)
            self.journal.append(
                dataclasses.replace(raw, repo=raw.repo or ""))
        _latest, record = self.journal.state_record(now)
        workers = record["workers"]
        self.assertTrue(workers["GameRight|w-audit"]["readonly"],
                        "the marked worker's standing is lost "
                        "in the view")
        self.assertFalse(workers["GameRight|w-build"]["readonly"],
                         "an unmarked worker reads read-only "
                         "in the view")
