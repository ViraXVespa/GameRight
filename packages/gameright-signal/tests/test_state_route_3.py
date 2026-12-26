from __future__ import annotations
from stateroutekit import *  # noqa: F401,F403
import json
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from stateroutekit import NOW, apply_patch_answer, event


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
