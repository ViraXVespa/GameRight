from __future__ import annotations
from gameright.signal.sources import FixtureRuntime, WorkerRecord


def rec(worker_id="w-1", **kw):
    base = dict(sub_contact="main", issue_ref="#966", started_at=100.0, last_heartbeat=100.0)
    base.update(kw)
    return WorkerRecord(worker_id, **base)


def fixture(*workers):
    source = FixtureRuntime()
    for worker in workers:
        source.add(worker)
    return source


def vanish(source, worker_id):
    source._workers.pop(worker_id)
