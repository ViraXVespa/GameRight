"""The orphan-finish flag (GR #1419): a worker.finished the
publish intake accepts with no standing start under its key
is flagged in the journal in the act — worker.orphan_finish,
provenance derived — in its three forms (mis-keyed,
duplicate, orphan). A finish that lands on a standing start,
including by the fold's ref-less adoption, earns no flag.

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

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler, publish_event  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402


class OrphanFinishTests(unittest.TestCase):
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

    def serve(self):
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, self.tokens, "hook-secret"))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()

    def post(self, kind: str, worker: str, ref: str, source_key: str):
        return publish_event(
            f"http://127.0.0.1:{self.port}", self.token,
            {"type": kind, "source_key": source_key,
             "worker": worker, "sub_contact": "GameRight",
             "refs": {"issue_ref": ref} if ref else {},
             "summary": f"{worker} {kind} {ref}"})

    def flags(self) -> list:
        result = self.journal.read()
        return [ev for _, ev in result.events
                if ev.type == "worker.orphan_finish"]

    def test_a_finish_on_a_standing_start_earns_no_flag(self):
        self.serve()
        self.post("worker.started", "seat-1", "GameRight#100", "of:1")
        self.post("worker.finished", "seat-1", "GameRight#100", "of:2")
        self.assertEqual(self.flags(), [])

    def test_a_mis_keyed_finish_is_flagged_in_the_act(self):
        self.serve()
        self.post("worker.started", "seat-1", "GameRight#100", "of:3")
        self.post("worker.finished", "seat-1", "GameRight#200", "of:4")
        flags = self.flags()
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0].provenance, "derived")
        self.assertEqual(flags[0].refs["form"], "mis-keyed")
        self.assertEqual(flags[0].refs["issue_ref"], "GameRight#200")
        self.assertEqual(flags[0].worker, "seat-1")

    def test_a_finish_with_no_start_anywhere_is_flagged_orphan(self):
        self.serve()
        self.post("worker.finished", "seat-9", "GameRight#100", "of:5")
        flags = self.flags()
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0].refs["form"], "orphan")

    def test_a_second_finish_is_flagged_duplicate(self):
        self.serve()
        self.post("worker.started", "seat-1", "GameRight#100", "of:6")
        self.post("worker.finished", "seat-1", "GameRight#100", "of:7")
        self.post("worker.finished", "seat-1", "GameRight#100", "of:8")
        flags = self.flags()
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0].refs["form"], "duplicate")

    def test_a_refless_finish_adopts_the_standing_start(self):
        self.serve()
        self.post("worker.started", "seat-1", "GameRight#100", "of:9")
        self.post("worker.finished", "seat-1", "", "of:10")
        self.assertEqual(self.flags(), [])

    def test_a_start_journaled_before_the_handler_still_stands(self):
        now = time.time()
        self.journal.append(make_event(
            "worker.started", occurred_at=now - 60, observed_at=now - 60,
            provenance="reported", source_key="of:11", source_record={},
            ingress="test", sub_contact="GameRight", worker="seat-1",
            refs={"issue_ref": "GameRight#100"},
            summary="seat-1 started"))
        self.serve()
        self.post("worker.finished", "seat-1", "GameRight#100", "of:12")
        self.assertEqual(self.flags(), [])


if __name__ == "__main__":
    unittest.main()
