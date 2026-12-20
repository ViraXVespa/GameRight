"""Canonical worker identity at ingest (GR #1539): a worker
is keyed by its runtime id, and a desk-emitted named id
resolves to it as an alias at the publish intake — so one
worker can never stand twice in the open set. The census's
specimen stands as this suite's shape: one work item, a
started under the runtime id and a started under a desk
name, is one standing worker, and the name's standing start
closes in the act the binding is proved.

The suite in unittest form — CI's suites run unittest
discovery in a plain interpreter, the house's standing form.
"""

from __future__ import annotations

import sys
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler, publish_event  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

UUID = "27f2f457-1111-4222-8333-444455556666"
NAME = "studio-remainders-landing-2026-12-20"
REF = "DepthDriver#1898"


class AliasIngestTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        self.tokens = TokenStore(self.tmp_path / "tokens.json")
        self.token = self.tokens.issue("desk")
        self.server = None

    def tearDown(self):
        if self.server is not None:
            self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def seed(self, worker: str, source_key: str, at: float):
        self.journal.append(make_event(
            "worker.started", occurred_at=at, observed_at=at,
            provenance="reported", source_key=source_key,
            source_record={}, ingress="test",
            sub_contact="DepthDriver", worker=worker,
            refs={"issue_ref": REF},
            summary=f"{worker} started {REF}"))

    def serve(self):
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, self.tokens, "hook-secret"))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()

    def post(self, kind: str, worker: str, source_key: str):
        return publish_event(
            f"http://127.0.0.1:{self.port}", self.token,
            {"type": kind, "source_key": source_key,
             "worker": worker, "sub_contact": "DepthDriver",
             "refs": {"issue_ref": REF},
             "summary": f"{worker} {kind} {REF}"})

    def events(self) -> list:
        return [ev for _, ev in self.journal.read().events]

    def folded(self) -> dict:
        pairs = self.journal.read().events
        return statefold.build_record(
            pairs, now=time.time(), samples=[],
            journal_total=self.journal.count())

    def test_a_named_id_binds_to_the_runtime_id_at_ingest(self):
        now = time.time()
        self.seed(UUID, "alias:1", now - 600)
        self.seed(NAME, "alias:2", now - 500)
        self.serve()
        # The name emits again on the same item: the same-item
        # standing join proves the binding — exactly one
        # runtime-id worker stands on the item at this desk.
        self.post("worker.started", NAME, "alias:3")
        stored = [e for e in self.events()
                  if e.source_key == "alias:3"]
        (posted,) = stored
        self.assertEqual(posted.worker, UUID)
        self.assertEqual(posted.refs["worker_named"], NAME)
        # The name's own standing start closes in the act.
        finishes = [e for e in self.events()
                    if e.type == "worker.finished"
                    and e.worker == NAME]
        self.assertEqual(len(finishes), 1)
        self.assertEqual(finishes[0].refs["alias_of"], UUID)
        self.assertEqual(finishes[0].provenance, "derived")
        # One worker stands in the open set, under its
        # runtime id — never twice.
        rec = self.folded()
        open_workers = [w for w in rec["workers"].values() if w["open"]]
        self.assertEqual(len(open_workers), 1)
        self.assertEqual(open_workers[0]["name"], UUID)
        self.assertEqual(rec["counts"]["workers"], 1)

    def test_the_binding_stands_for_the_names_later_emissions(self):
        now = time.time()
        self.seed(UUID, "alias:1", now - 600)
        self.seed(NAME, "alias:2", now - 500)
        self.serve()
        self.post("worker.started", NAME, "alias:3")
        # The learned binding carries: the name's finish
        # lands on the runtime id's standing lifecycle, and
        # no orphan flag stands against it.
        self.post("worker.finished", NAME, "alias:4")
        stored = [e for e in self.events()
                  if e.source_key == "alias:4"]
        self.assertEqual(stored[0].worker, UUID)
        self.assertEqual(
            [e for e in self.events()
             if e.type == "worker.orphan_finish"], [])
        rec = self.folded()
        self.assertEqual(rec["counts"]["workers"], 0)

    def test_an_unprovable_name_stands_as_emitted(self):
        # No runtime-id worker stands on the item: the join
        # proves nothing, and the emission stands as written
        # — a binding is never guessed.
        self.serve()
        self.post("worker.started", NAME, "alias:9")
        stored = [e for e in self.events()
                  if e.source_key == "alias:9"]
        self.assertEqual(stored[0].worker, NAME)
        self.assertNotIn("worker_named", stored[0].refs or {})


if __name__ == "__main__":
    unittest.main()
