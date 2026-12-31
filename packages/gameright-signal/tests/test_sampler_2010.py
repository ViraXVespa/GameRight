"""The standing sampler's specimens (GR #2010).

The figures derivation is judged on a recording fake —
no store stands for it. The sampler's tick is judged
with the read layer's read stubbed and the interval
shortened: the loop must write on its cadence, from
the standing document, and survive a failed cycle.
The PG-backed read of the window the sampler feeds
stands proved by the domainserve family's series test
over its own cluster.
"""
from __future__ import annotations

import threading
import time
import unittest

from gameright.signal.publish import domain_serve_sampler
from gameright.signal.publish.domain_serve_health import (
    DomainServeHealth,
)
from gameright.signal.publish.domain_serve_sampler import (
    DomainServeSampler,
)


class _RecordingDb:
    def __init__(self):
        self.inserts = []

    def execute(self, sql, params):
        self.inserts.append(params)

    def commit(self):
        pass

    def close(self):
        pass


def _health(db=None, connect=None):
    health = object.__new__(DomainServeHealth)
    if connect is not None:
        health._connect = connect
    elif db is not None:
        health._connect = lambda **kw: db
    return health


def _document():
    return {"state": {"workers": [
        {"id": 1, "standing": "open", "kind": "desk", "parent_id": None,
         "desk_name": "GameRight", "name": "GameRight"},
        {"id": 2, "standing": "open", "kind": "", "parent_id": 7,
         "desk_name": "GameRight", "name": "parented-seat"},
        {"id": 3, "standing": "open", "kind": "desk", "parent_id": None,
         "desk_name": "DepthDriver", "name": "DepthDriver"},
        {"id": 4, "standing": "open", "kind": "", "parent_id": None,
         "desk_name": "own-name-seat", "name": "own-name-seat"},
        {"id": 5, "standing": "closed", "kind": "", "parent_id": None,
         "desk_name": "DepthDriver", "name": "finished-seat"},
    ]}}


class NoteSampleFiguresTests(unittest.TestCase):
    def test_the_sample_counts_the_standing_set(self):
        # GR #2010 with GR #2669's contract: the figures
        # are the workers standing open, and the desks
        # of the layer's declared desk set standing
        # among them — the rows of kind desk, the set
        # the assignments name. Four workers stand open;
        # two are desks. The own-name seat root names
        # itself as its own desk and counts as a worker
        # only: a census of root names would read three
        # desks here. The finished row stands nowhere
        # in the count.
        db = _RecordingDb()
        _health(db).note_sample(1_700_000_000.0, 2, _document())
        self.assertEqual(len(db.inserts), 1)
        at, viewers, desks, workers, users = db.inserts[0]
        self.assertEqual((desks, workers), (2, 4))
        self.assertEqual((viewers, users), (2, 2))

    def test_the_sample_counts_the_open_set(self):
        # GR #2680: the workers figure is the open set —
        # a standing row that is placed, not stale, and
        # under no open flag stop. Staged in the live
        # population's shape: beside a desk and a live
        # seat stand a stale seat, an unplaceable row
        # (no id, no desk), and a flag-stopped seat. The
        # standing form counted every standing-open row
        # (five here); the figure reads two.
        document = {"state": {
            "workers": [
                {"id": 1, "standing": "open", "kind": "desk",
                 "parent_id": None, "desk_name": "GameRight",
                 "name": "GameRight", "stale": False},
                {"id": 2, "standing": "open", "kind": "",
                 "parent_id": 1, "desk_name": "GameRight",
                 "name": "live-seat", "stale": False},
                {"id": 3, "standing": "open", "kind": "",
                 "parent_id": 1, "desk_name": "GameRight",
                 "name": "stale-seat", "stale": True},
                {"id": None, "standing": "open", "kind": "",
                 "parent_id": None, "desk_name": None,
                 "name": "unplaceable-row", "stale": False},
                {"id": 5, "standing": "open", "kind": "",
                 "parent_id": 1, "desk_name": "GameRight",
                 "name": "stopped-seat", "stale": False},
            ],
            "flag_stops": [
                {"worker_id": 5, "open": True},
                {"worker_id": 2, "open": False},
            ],
        }}
        db = _RecordingDb()
        _health(db).note_sample(1_700_000_000.0, 1, document)
        self.assertEqual(len(db.inserts), 1)
        at, viewers, desks, workers, users = db.inserts[0]
        self.assertEqual((desks, workers), (1, 2))

    def test_a_failed_sample_never_raises(self):
        def refused(**kw):
            raise RuntimeError("the store refused")

        _health(connect=refused).note_sample(
            1_700_000_000.0, 0, _document())


class SamplerTickTests(unittest.TestCase):
    def test_the_sampler_writes_on_its_cadence(self):
        # One sample per interval from the standing
        # document, whatever any reader does — and a
        # cycle whose read fails does not end the loop:
        # the next tick writes.
        from gameright.signal import domainread

        db = _RecordingDb()
        health = _health(db)
        calls = {"n": 0}

        def flaky_read(_db):
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("the read failed")
            return _document()

        original_read = domainread.read_page_state
        original_interval = domain_serve_sampler.SAMPLE_INTERVAL_SECONDS
        domainread.read_page_state = flaky_read
        domain_serve_sampler.SAMPLE_INTERVAL_SECONDS = 0.05
        stop = threading.Event()
        try:
            sampler = object.__new__(DomainServeSampler)
            sampler._connect = health._connect
            sampler.note_sample = health.note_sample
            sampler.start_sampler(stop, viewers=lambda: 1)
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline and len(db.inserts) < 2:
                time.sleep(0.02)
        finally:
            stop.set()
            domainread.read_page_state = original_read
            domain_serve_sampler.SAMPLE_INTERVAL_SECONDS = original_interval
        self.assertGreaterEqual(len(db.inserts), 2)
        for _at, _viewers, desks, workers, _users in db.inserts:
            self.assertEqual((desks, workers), (2, 4))


if __name__ == "__main__":
    unittest.main()
