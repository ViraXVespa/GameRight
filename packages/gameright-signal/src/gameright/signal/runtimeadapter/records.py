from __future__ import annotations
import json
import subprocess
from ..sources import WorkerRecord


_TYPE_ORDER = {"worker.started": 0, "worker.flag_stopped": 1,
               "worker.flag_cleared": 2, "worker.finished": 3,
               "worker.heartbeat_missed": 4}


def _worker_from_dict(data: dict) -> WorkerRecord:
    known = {name for name in WorkerRecord.__dataclass_fields__}
    return WorkerRecord(**{k: v for k, v in data.items() if k in known})


def _snapshot(worker: WorkerRecord) -> WorkerRecord:
    """The scaffolding's copy of a record: a source that mutates
    its records in place must not rewrite what the adapter last
    saw — the vanished-worker derivation reads the retained copy."""
    return _worker_from_dict(worker.record_dict())


def _started_refs(worker: WorkerRecord) -> dict:
    """A started event's refs: the work's anchor and its
    parent, and — where the record states it — the worker's
    read-only standing (#1453), carried as a ref so the
    pool-staffing comparison reads the class from the fold
    the way it reads the gpu lane's job ids. The agent id
    and the private standing (#2793) ride the same form:
    the id the Monitor's legs key on, and the dispatch's
    mark, which the write side reads off the refs to
    record the mark in the layer and land nothing."""
    refs = {"issue_ref": worker.issue_ref, "parent": worker.parent}
    if worker.readonly:
        refs["readonly"] = True
    if worker.agent_id:
        refs["agent_id"] = worker.agent_id
    if worker.private:
        refs["private"] = True
    return refs


def _started_key(worker: WorkerRecord) -> str:
    return f"runtime:{worker.worker_id}:started:{worker.started_at:.3f}"


def _finished_key(worker: WorkerRecord, stamp: float) -> str:
    return f"runtime:{worker.worker_id}:finished:{stamp:.3f}"


def _missed_key(worker: WorkerRecord) -> str:
    return f"runtime:{worker.worker_id}:heartbeat_missed:{worker.last_heartbeat:.3f}"


def _flag_stopped_key(worker: WorkerRecord, stamp: float) -> str:
    return f"runtime:{worker.worker_id}:flag_stopped:{stamp:.3f}"


def _flag_cleared_key(worker: WorkerRecord, stamp: float) -> str:
    return f"runtime:{worker.worker_id}:flag_cleared:{stamp:.3f}"


class CommandRuntimeSource:
    """The live runtime source: runs the deployment's configured
    command and reads its JSON worker list (``{"workers": [...]}``).
    The argv is configuration — this module hard-codes no host, no
    path, no store (§3.3's cross-check, in CommandQueueSource's
    shape)."""

    def __init__(self, argv: list[str]):
        self.argv = argv

    def workers(self) -> list[WorkerRecord]:
        proc = subprocess.run(self.argv, capture_output=True, text=True, check=True)
        payload = json.loads(proc.stdout)
        return [_worker_from_dict(raw) for raw in payload.get("workers", [])]
