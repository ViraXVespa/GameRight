from __future__ import annotations
from ..envelope import FLAG_CLEARANCES, FLAG_SPECIES, make_event
from ..sources import WorkerRecord
from .records import _finished_key, _missed_key, _snapshot, _started_key, _started_refs


class RuntimeObserved:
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
            assignment_steps=worker.assignment_steps,
            assignment_routing=worker.assignment_routing,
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
            assignment_steps=worker.assignment_steps,
            assignment_routing=worker.assignment_routing,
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
