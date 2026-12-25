from __future__ import annotations
import time
from ..queue_model import (
    JobRecord, QueueConfig, QueueReadError, ResultRecord, SECTIONS,
    QueueSnapshot, StagedEntry, epoch_of)


class QueueSource:
    """A snapshot provider. snapshot() raises QueueReadError on a
    failed read; it never returns a partial snapshot as if whole."""

    def snapshot(self) -> QueueSnapshot:
        raise NotImplementedError


class DictQueueSource(QueueSource):
    """A source over plain dicts — the fixture queue of the scripted
    movement suite (§9), and this package's tests. Feed it successive
    states with set_state(); each snapshot() reads the current one.
    State shape: {"pending": [job...], "running": [job...],
    "done": [{"job": job, "result": result}...], "staged": [entry...]}.
    A state of None reads as a failure.
    """

    def __init__(self, state: dict | None = None, clock=None):
        self._state = state
        self._sections_ok = None
        self._clock = clock or time.time

    def set_state(self, state: dict | None, sections_ok: dict = None):
        self._state = state
        self._sections_ok = sections_ok

    def snapshot(self) -> QueueSnapshot:
        if self._state is None:
            raise QueueReadError("fixture source set to a failed read")
        state = self._state
        if self._sections_ok is not None:
            state = dict(state)
            state["sections"] = self._sections_ok
        return snapshot_from_state(state, self._clock())


def snapshot_from_state(state: dict, now) -> QueueSnapshot:
    """Build a snapshot from the plain-dict state shape (the shape
    DictQueueSource takes and LiveQueueSource's blob is normalised
    into, so the live reader's parsing is testable without SSH)."""
    snap = QueueSnapshot(taken_at=epoch_of(now, time.time()))
    for data in state.get("pending", []):
        job = JobRecord.from_dict(data)
        snap.pending[job.id] = job
        snap.jobs[job.id] = job
    for data in state.get("running", []):
        job = JobRecord.from_dict(data)
        snap.running[job.id] = job
        snap.jobs[job.id] = job
    for pair in state.get("done", []):
        result = ResultRecord.from_dict(pair.get("result") or {})
        snap.done[result.job_id] = result
        job_data = pair.get("job")
        if job_data:
            job = JobRecord.from_dict(job_data)
            snap.jobs.setdefault(job.id, job)
    for data in state.get("staged", []):
        entry = StagedEntry.from_dict(data)
        snap.staged[entry.id] = entry
    for data in state.get("pending_cpu", []):
        job = JobRecord.from_dict(data)
        snap.pending_cpu[job.id] = job
        snap.jobs.setdefault(job.id, job)
    for data in state.get("running_cpu", []):
        job = JobRecord.from_dict(data)
        snap.running_cpu[job.id] = job
        snap.jobs.setdefault(job.id, job)
    for route, decl in (state.get("chain_routes") or {}).items():
        if isinstance(decl, dict):
            snap.chain_routes[str(route)] = dict(decl)
    watch = state.get("watch")
    if isinstance(watch, dict):
        snap.watch = dict(watch)
    raw_sections = state.get("sections") or {}
    snap.sections_ok = {name: bool(raw_sections.get(name, True))
                        for name in SECTIONS}
    return snap
