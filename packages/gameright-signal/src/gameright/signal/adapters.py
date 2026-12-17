"""The spine's own adapters (plan §3.3–§3.5): intake from the
systems of record that carry no Tranche 2 seat of their own.

The two Tranche 2 adapters of record stand in their own modules:
``githubadapter`` (GitHub, §3.1 — webhook-first, polling as the
reconciliation fallback) and ``queue_adapter`` (the GPU queue,
§3.2). This module carries the remaining three:

- the **worker runtime** (§3.3): reported emissions from the
  dispatch/finish wrappers, cross-checked by an observed poll
  over the runtime source (a missed heartbeat is observed, never
  reported);
- the **gates registry** (§3.4): the registry file's state
  changes, re-read per poll;
- the **flag surface** (§3.5): the Author's flags, raised and
  cleared (ageing is the router's timer work, from raised_at).

Every adapter is clock-explicit: ``poll(now)`` takes the reading
time, so the scripted suite drives time rather than waiting for
it. A poll adapter's first poll establishes its baseline silently
— movement is what changes after the baseline, which is what
keeps a fresh deployment from firing a signal for all of history.
"""

from __future__ import annotations

from .envelope import make_event
from .sources import FlagRecord, GateRecord, WorkerRecord


class RuntimeAdapter:
    """Worker lifecycle (§3.3): reported emissions from the
    dispatch/finish wrappers, cross-checked by the observed poll
    over the runtime source."""

    name = "runtime"

    def __init__(self, source=None):
        self.source = source
        self._baseline = False
        self._states: dict[str, str] = {}
        self._missed: set[tuple[str, float]] = set()

    def report_started(self, worker: WorkerRecord, now: float):
        return make_event(
            "worker.started", occurred_at=worker.started_at, observed_at=now, provenance="reported",
            source_key=f"runtime:{worker.worker_id}:started:{worker.started_at:.3f}",
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref},
            summary=f"Worker {worker.worker_id} started ({worker.issue_ref})",
            line=worker.line,
            label=worker.label,
        )

    def report_finished(self, worker: WorkerRecord, now: float, proof_ref: str = ""):
        return make_event(
            "worker.finished", occurred_at=worker.finished_at or now, observed_at=now, provenance="reported",
            source_key=f"runtime:{worker.worker_id}:finished:{(worker.finished_at or now):.3f}",
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "proof_ref": proof_ref},
            summary=f"Worker {worker.worker_id} finished",
            line=worker.line,
        )

    def poll(self, now: float) -> list:
        events = []
        if self.source is None:
            return events
        first = not self._baseline
        for worker in self.source.workers():
            prev = self._states.get(worker.worker_id)
            if prev is None and not first:
                events.append(make_event(
                    "worker.started", occurred_at=worker.started_at, observed_at=now, provenance="observed",
                    source_key=f"runtime:{worker.worker_id}:started:{worker.started_at:.3f}",
                    source_record=worker.record_dict(), ingress=self.name,
                    sub_contact=worker.sub_contact, worker=worker.worker_id,
                    refs={"issue_ref": worker.issue_ref},
                    summary=f"Worker {worker.worker_id} started (observed)",
                ))
            if worker.state == "running" and now - worker.last_heartbeat > worker.heartbeat_interval:
                miss_key = (worker.worker_id, worker.last_heartbeat)
                if miss_key not in self._missed:
                    self._missed.add(miss_key)
                    events.append(make_event(
                        "worker.heartbeat_missed", occurred_at=worker.last_heartbeat + worker.heartbeat_interval,
                        observed_at=now, provenance="observed",
                        source_key=f"runtime:{worker.worker_id}:heartbeat_missed:{worker.last_heartbeat:.3f}",
                        source_record=worker.record_dict(), ingress=self.name,
                        sub_contact=worker.sub_contact, worker=worker.worker_id,
                        refs={"issue_ref": worker.issue_ref, "last_heartbeat": worker.last_heartbeat},
                        summary=f"Worker {worker.worker_id} heartbeat lost",
                    ))
            self._states[worker.worker_id] = worker.state
        self._baseline = True
        return events


class GatesAdapter:
    """Gate movement (§3.4): the registry file's state changes."""

    name = "gates"

    def __init__(self, source):
        self.source = source
        self._baseline = False
        self._states: dict[str, str] = {}
        self._changes: dict[str, int] = {}

    def poll(self, now: float) -> list:
        events = []
        first = not self._baseline
        for gate in self.source.gates():
            prev = self._states.get(gate.gate_id)
            if prev is not None and prev != gate.state and not first:
                self._changes[gate.gate_id] = self._changes.get(gate.gate_id, 0) + 1
                events.append(make_event(
                    "gate.changed", occurred_at=now, observed_at=now, provenance="observed",
                    source_key=f"gates:{gate.gate_id}:{gate.state}:{self._changes[gate.gate_id]}",
                    source_record=gate.record_dict(), ingress=self.name,
                    refs={"gate": gate.gate_id, "from": prev, "to": gate.state},
                    summary=f"Gate {gate.gate_id} {prev} → {gate.state}: {gate.title}",
                ))
            self._states[gate.gate_id] = gate.state
        self._baseline = True
        return events


class FlagsAdapter:
    """The Author's flags on the studio surface (§3.5): raised and
    cleared. Ageing is the router's timer work, from raised_at."""

    name = "flags"

    def __init__(self, source, principal_persons: tuple[str, ...] = ()):
        self.source = source
        self.principal_persons = principal_persons
        self._baseline = False
        self._seen: dict[str, bool] = {}

    def poll(self, now: float) -> list:
        events = []
        first = not self._baseline
        for flag in self.source.flags():
            prev_resolved = self._seen.get(flag.flag_id)
            if prev_resolved is None:
                if not first:
                    events.append(self._flag_event("flag.raised", flag, flag.raised_at, now))
            elif not prev_resolved and flag.resolved:
                events.append(self._flag_event("flag.cleared", flag, now, now))
            self._seen[flag.flag_id] = flag.resolved
        self._baseline = True
        return events

    def _flag_event(self, type: str, flag: FlagRecord, occurred: float, now: float):
        return make_event(
            type, occurred_at=occurred, observed_at=now, provenance="observed",
            source_key=f"flags:{flag.flag_id}:{type.rsplit('.', 1)[-1]}:{occurred:.3f}",
            source_record=flag.record_dict(), ingress=self.name,
            refs={"flag": flag.flag_id, "person": flag.person,
                  "principal_flag": flag.person in self.principal_persons, "subject": flag.subject},
            summary=f"Flag {flag.flag_id} {type.rsplit('.', 1)[-1]} by {flag.person} ({flag.subject})",
        )
