from __future__ import annotations
import json
from pathlib import Path
from ..envelope import FLAG_CLEARANCES, FLAG_SPECIES, make_event
from ..sources import WorkerRecord
from .flags import EmissionRefused, _derive_flag
from .records import _finished_key, _flag_cleared_key, _flag_stopped_key, _started_key, _started_refs, _worker_from_dict


class RuntimeReports:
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
            assignment_steps=worker.assignment_steps,
            assignment_routing=worker.assignment_routing,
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
            assignment_steps=worker.assignment_steps,
            assignment_routing=worker.assignment_routing,
        )
        self._derived.add(event.dedupe_key)
        self._finish_derived.add(worker.worker_id)
        return event

    def report_flag_stopped(self, worker: WorkerRecord, now: float, *,
                            species: str, act_blocked: str, tree: str,
                            at: float):
        """The flag stop (#1693), reported by the surface that
        saw it, in the act: the seat, the tree, the act the
        flag blocked and the flag's species — the notice's
        existence and species, never its text or the flagged
        content, which no field of the event carries."""
        event = make_event(
            "worker.flag_stopped", occurred_at=at, observed_at=now, provenance="reported",
            source_key=_flag_stopped_key(worker, at),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "parent": worker.parent,
                  "species": species, "act_blocked": act_blocked,
                  "tree": tree},
            summary=f"Worker {worker.worker_id} stopped on a flag ({species})",
            line=worker.line,
            phase=worker.phase,
            door=worker.door,
            assignment_steps=worker.assignment_steps,
            assignment_routing=worker.assignment_routing,
        )
        self._derived.add(event.dedupe_key)
        return event

    def report_flag_cleared(self, worker: WorkerRecord, now: float, *,
                            clearance: str, at: float,
                            owner_word: str = ""):
        """The stop's clearance (#1693): the closing event in
        the same vocabulary — the seat and the clearance's
        form (a re-seating, the review's pass), and, where
        the owner's word was given, that record beside the
        form (#2277): her word is the authority the
        clearance answers to, not a form of its own. And
        nothing the flag was about."""
        refs = {"issue_ref": worker.issue_ref, "parent": worker.parent,
                "clearance": clearance}
        if owner_word:
            refs["owner_word"] = owner_word
        event = make_event(
            "worker.flag_cleared", occurred_at=at, observed_at=now, provenance="reported",
            source_key=_flag_cleared_key(worker, at),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs=refs,
            summary=f"Worker {worker.worker_id} flag stop cleared ({clearance})",
            line=worker.line,
            phase=worker.phase,
            door=worker.door,
            assignment_steps=worker.assignment_steps,
            assignment_routing=worker.assignment_routing,
        )
        self._derived.add(event.dedupe_key)
        return event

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
        if act in ("flag-stopped", "flag-cleared"):
            # A flag act that cannot derive is an intake error
            # (#1693), never an ignored line: the stop it
            # carried is exactly the signal this chain exists
            # not to lose.
            try:
                return _derive_flag(
                    self, worker, act, payload.get("flag"),
                    payload.get("at"), now)
            except EmissionRefused:
                self.intake_errors += 1
                return None
        self.intake_ignored += 1
        return None
