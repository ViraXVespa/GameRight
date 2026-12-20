"""The worker runtime adapter (signaling plan §3.3) — the
adapter of record for the runtime, landed under issue #1018
from PR #967's preserved branch, where it stood as the
superset of the spine's interim deriver. The interim retires
onto this module at this landing, as the GitHub interim
retired onto ``githubadapter`` at #957's.

Carries the lifecycle of Muse workers: spawned, heartbeat,
finished, died. Two intake paths, deliberately redundant (§2):

- **Reported.** Desks and main emit through a thin dispatch/
  finish wrapper — the same act that spawns or closes out a
  worker writes the event. The derivers below
  (``report_started`` / ``report_finished``) are that seam; the
  emission-log intake is its file form, reading the append file
  ``sources.py`` states ("worker emissions through the
  file the dispatch/finish wrappers append to"). The shipped
  producer of that file is ``gameright signal emit``.
- **Observed.** A poll over the runtime's own list (a
  ``RuntimeSource``) cross-checks what the reported path missed:
  a worker that appears without a wrapper's word, a finish whose
  wrapper never fired, a heartbeat that stopped, a worker that
  vanished from the list entirely.

Emits §3.6-envelope events (envelope.py), ingress ``runtime``:

    worker.started            reported + observed
    worker.finished           reported (proof ref carried) +
                              observed (the flip in the list)
    worker.heartbeat_missed   observed only — the router turns it
                              into the worker.died signal (§5 #4)

Each event's ``source_key`` is a function of the source record and
the transition only — never of the intake path — so the same
movement derived by both paths keys identically and fires once:

    runtime:{worker_id}:started:{started_at:.3f}
    runtime:{worker_id}:finished:{finished_at:.3f}
    runtime:{worker_id}:heartbeat_missed:{last_heartbeat:.3f}

Within one adapter process, a movement derived by either path is
not re-derived by the other (the derived keys are the adapter's
scaffolding); across processes, the journal's idempotent append
on the dedupe key is the backstop. A sink with the journal's shape
(any object carrying ``append(event)``) may be attached; poll()
then appends every event it derives and still returns them.

The record's own fields ride the events whole: the worker's
viewer line and work label (#951) on the derivers that carry
them, and the record's ``parent`` in every lifecycle event's
refs — the parent field on the runtime emission form the
tree's stated form on #951 assigns to issue #1018's cure, so
the delegation tree reads from the journal at its true depth.
A record's read-only standing (#1453) rides its started
event's refs the same way, stated only where the record
states it: the pool-staffing comparison reads the class
from the fold, never from a second record.

Replaces: main's memory of who is running what. Leaves alone:
how desks brief and steer their workers.

Stated forms this adapter makes where the plan leaves the shape
to the build (flagged on issue #966, carried whole at #1018):

* **Baseline, then diff.** The first poll on each path establishes
  its baseline silently: the emission watermark starts at the
  file's standing end, the list scaffolding at the standing
  records. History is not re-reported; the journal's replay and
  the reconciler own cold-start truth.
* **The catch-up chain.** A worker first seen (after baseline)
  already finished emits its missed chain in source order —
  started, then finished — derived from the one terminal record.
* **The vanished worker.** A worker that disappears from the list
  while running is not forgotten: its last-seen record is retained
  as scaffolding, and when its declared interval passes with no
  finish and no heartbeat, the one heartbeat-missed derivation
  fires from the retained record, with ``refs["absent"]`` true.
  One derivation path for death (§5 #4's definition: a spawn
  record with no finish and no heartbeat past the declared
  interval), two triggers — present-but-stale, absent.
* **A finish's identity is its finished_at.** A finished line in
  the emission log whose record carries no ``finished_at`` is
  malformed for identity purposes and counts as an intake error,
  never an event with an invented stamp. On the observed path, a
  finished record without ``finished_at`` derives once, stamped
  at the first seeing poll, and the scaffolding prevents any
  re-derivation.
* **Heartbeats are not journal events.** The lifecycle's heartbeat
  is carried by the source record's ``last_heartbeat`` and by the
  missed derivation when it stops. The emission log's acts are
  the two wrapper acts; a well-formed line of any other act is
  ignored by stated form (``intake_ignored``), a malformed line
  is an error (``intake_errors``) — both counts stand on the
  adapter, neither is ever an event.
* **Poll order.** One poll's events return in source order:
  sorted by ``occurred_at``, started before finished before
  heartbeat_missed at equal stamps.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .envelope import make_event
from .sources import WorkerRecord

_TYPE_ORDER = {"worker.started": 0, "worker.finished": 1, "worker.heartbeat_missed": 2}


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
    the way it reads the gpu lane's job ids."""
    refs = {"issue_ref": worker.issue_ref, "parent": worker.parent}
    if worker.readonly:
        refs["readonly"] = True
    return refs


def _started_key(worker: WorkerRecord) -> str:
    return f"runtime:{worker.worker_id}:started:{worker.started_at:.3f}"


def _finished_key(worker: WorkerRecord, stamp: float) -> str:
    return f"runtime:{worker.worker_id}:finished:{stamp:.3f}"


def _missed_key(worker: WorkerRecord) -> str:
    return f"runtime:{worker.worker_id}:heartbeat_missed:{worker.last_heartbeat:.3f}"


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


class RuntimeAdapter:
    """Worker lifecycle (§3.3): reported emissions from the
    dispatch/finish wrappers, cross-checked by the observed poll
    over the runtime source. The adapter of record for the
    runtime; the spine's interim deriver in ``adapters.py``
    retires onto this module."""

    name = "runtime"

    def __init__(self, source=None, *, sink=None, emissions_path=None):
        self.source = source
        self.sink = sink
        self.emissions_path = emissions_path
        self.intake_errors = 0
        self.intake_ignored = 0
        self._baseline = False
        self._seen: dict[str, WorkerRecord] = {}
        self._derived: set[str] = set()
        self._finish_derived: set[str] = set()
        self._missed: set[tuple[str, float]] = set()
        self._emission_offset: int | None = None

    # -- the reported seam: the wrappers' derivers ----------------

    def report_started(self, worker: WorkerRecord, now: float):
        event = make_event(
            "worker.started", occurred_at=worker.started_at, observed_at=now, provenance="reported",
            source_key=_started_key(worker),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs=_started_refs(worker),
            summary=f"Worker {worker.worker_id} started ({worker.issue_ref})",
            line=worker.line,
            label=worker.label,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        return event

    def report_finished(self, worker: WorkerRecord, now: float, proof_ref: str = ""):
        stamp = worker.finished_at or now
        event = make_event(
            "worker.finished", occurred_at=stamp, observed_at=now, provenance="reported",
            source_key=_finished_key(worker, stamp),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "proof_ref": proof_ref, "parent": worker.parent},
            summary=f"Worker {worker.worker_id} finished",
            line=worker.line,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        self._finish_derived.add(worker.worker_id)
        return event

    # -- the reported intake: the wrappers' emission log ----------

    def _poll_emissions(self, now: float) -> list:
        events = []
        path = Path(self.emissions_path)
        if not path.is_file():
            if self._emission_offset is None:
                self._emission_offset = 0
            return events
        data = path.read_bytes()
        if self._emission_offset is None:
            # Baseline: history is not re-reported.
            self._emission_offset = len(data)
            return events
        chunk = data[self._emission_offset:]
        last_newline = chunk.rfind(b"\n")
        if last_newline < 0:
            return events  # a writer mid-append; the partial line waits
        complete = chunk[: last_newline + 1]
        self._emission_offset += len(complete)
        for raw_line in complete.decode("utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            event = self._event_from_emission(line, now)
            if event is not None:
                events.append(event)
        return events

    def _event_from_emission(self, line: str, now: float):
        try:
            payload = json.loads(line)
            act = payload["act"]
            worker = _worker_from_dict(payload["worker"])
            if not worker.worker_id:
                raise ValueError("emission carries no worker_id")
        except Exception:
            self.intake_errors += 1
            return None
        if act == "started":
            return self.report_started(worker, now)
        if act == "finished":
            if worker.finished_at is None:
                # A finish's identity is its finished_at; without
                # one the line cannot key, and no stamp is invented.
                self.intake_errors += 1
                return None
            return self.report_finished(worker, now, proof_ref=str(payload.get("proof_ref", "")))
        self.intake_ignored += 1
        return None

    # -- the observed cross-check ---------------------------------

    def _observed_started(self, worker: WorkerRecord, now: float):
        event = make_event(
            "worker.started", occurred_at=worker.started_at, observed_at=now, provenance="observed",
            source_key=_started_key(worker),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs=_started_refs(worker),
            summary=f"Worker {worker.worker_id} started (observed)",
            line=worker.line,
            label=worker.label,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        return event

    def _observed_finished(self, worker: WorkerRecord, now: float):
        stamp = worker.finished_at if worker.finished_at is not None else now
        event = make_event(
            "worker.finished", occurred_at=stamp, observed_at=now, provenance="observed",
            source_key=_finished_key(worker, stamp),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "proof_ref": "", "parent": worker.parent},
            summary=f"Worker {worker.worker_id} finished (observed)",
            line=worker.line,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        return event

    def _heartbeat_missed(self, worker: WorkerRecord, now: float, *, absent: bool):
        refs = {"issue_ref": worker.issue_ref, "last_heartbeat": worker.last_heartbeat,
                "parent": worker.parent}
        if absent:
            refs["absent"] = True
        event = make_event(
            "worker.heartbeat_missed", occurred_at=worker.last_heartbeat + worker.heartbeat_interval,
            observed_at=now, provenance="observed",
            source_key=_missed_key(worker),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs=refs,
            summary=f"Worker {worker.worker_id} heartbeat lost",
        )
        self._missed.add((worker.worker_id, worker.last_heartbeat))
        self._derived.add(event.dedupe_key)
        return event

    def _poll_observed(self, now: float) -> list:
        events = []
        if self.source is None:
            return events
        first = not self._baseline
        present: set[str] = set()
        for worker in self.source.workers():
            present.add(worker.worker_id)
            prev = self._seen.get(worker.worker_id)
            if first:
                self._seen[worker.worker_id] = _snapshot(worker)
                continue
            if worker.state == "finished":
                if prev is None and f"worker.started|{_started_key(worker)}" not in self._derived:
                    events.append(self._observed_started(worker, now))
                events.extend(self._derive_finish(worker, now))
            elif worker.state == "running":
                if prev is None and f"worker.started|{_started_key(worker)}" not in self._derived:
                    events.append(self._observed_started(worker, now))
                if now - worker.last_heartbeat > worker.heartbeat_interval:
                    if (worker.worker_id, worker.last_heartbeat) not in self._missed:
                        events.append(self._heartbeat_missed(worker, now, absent=False))
            self._seen[worker.worker_id] = _snapshot(worker)
        if not first:
            for worker_id, retained in list(self._seen.items()):
                if worker_id in present:
                    continue
                if retained.state == "finished":
                    del self._seen[worker_id]  # its finish stands derived; prune
                    continue
                if now - retained.last_heartbeat > retained.heartbeat_interval:
                    if (worker_id, retained.last_heartbeat) not in self._missed:
                        events.append(self._heartbeat_missed(retained, now, absent=True))
        self._baseline = True
        return events

    def _derive_finish(self, worker: WorkerRecord, now: float):
        """The observed finish, or nothing when either path has
        already derived this worker's finish. (The catch-up start
        is the caller's, separately: a first-seen-finished worker's
        start derives even when its finish arrived reported.) A
        finish derives once, by whichever path reaches it first:
        the derived set is keyed by the finish's stamp when the
        record carries one, and by worker alone when it does not
        (the stamp is then the first seeing poll's, and only the
        scaffolding can keep it singular)."""
        if worker.worker_id in self._finish_derived:
            return []
        stamp = worker.finished_at if worker.finished_at is not None else now
        if f"worker.finished|{_finished_key(worker, stamp)}" in self._derived:
            self._finish_derived.add(worker.worker_id)
            return []
        event = self._observed_finished(worker, now)
        self._finish_derived.add(worker.worker_id)
        return [event]

    # -- the poll --------------------------------------------------

    def poll(self, now: float) -> list:
        events = []
        if self.emissions_path is not None:
            events.extend(self._poll_emissions(now))
        events.extend(self._poll_observed(now))
        events.sort(key=lambda e: (e.occurred_at, _TYPE_ORDER.get(e.type, 9)))
        if self.sink is not None:
            for event in events:
                self.sink.append(event)
        return events
