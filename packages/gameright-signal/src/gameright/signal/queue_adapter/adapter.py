from __future__ import annotations
import time
from ..envelope import Event, make_event
from ..queue_model import (
    HOST_TZ, PRODUCTIVE, UNCLASSIFIED, VERIFICATION, JobRecord,
    QueueConfig, QueueReadError, QueueSnapshot, ResultRecord,
    SECTIONS, StagedEntry, classify_job, epoch_of)
from ..queue_source import (
    DictQueueSource, LiveQueueSource, QueueSource, live_ps,
    snapshot_from_state, watch_ps)
from .vocabulary import INGRESS, _job_evidence
from .jobs import QueueJobs
from .conditions import QueueConditions
from .terminal import QueueTerminal


class QueueAdapter(QueueJobs, QueueConditions, QueueTerminal):
    """Diffs successive queue snapshots into envelope events.

    poll() returns the events one read derives, appending each to
    the sink first when one is attached (any object with the
    journal's ``append(event)`` shape). State is held only as the
    last good snapshot plus the edge conditions — the adapter
    keeps no current-state database of its own beyond what the
    next diff needs, and the journal is the durable record.
    """

    def __init__(self, source: QueueSource, sink=None,
                 config: QueueConfig | None = None):
        self._source = source
        self._sink = sink
        self._config = config or QueueConfig()
        self._prev: QueueSnapshot | None = None
        self._announced_queued: set[str] = set()   # job/entry ids
        self._announced_started: set[str] = set()  # job ids
        self._announced_terminal: set[str] = set()  # job id + finished_at
        self._idle = False
        self._verification_only = False
        self._chain_stalled: set[str] = set()  # entry episode keys
        self.last_error: str | None = None
        self.last_error_at: float | None = None
        self.last_good_at: float | None = None
        self._degraded: list[str] = []

    # -- health ----------------------------------------------------

    def health(self) -> dict:
        return {
            "last_poll_ok": self.last_error is None,
            "last_error": self.last_error,
            "last_error_at": self.last_error_at,
            "last_good_at": self.last_good_at,
            "degraded_sections": list(self._degraded),
        }

    # -- the poll ---------------------------------------------------

    def poll(self) -> list[Event]:
        try:
            snap = self._source.snapshot()
        except QueueReadError as exc:
            # UNKNOWN, never idle: no events, no state change.
            self.last_error = str(exc)
            self.last_error_at = time.time()
            return []
        self.last_error = None
        self.last_good_at = snap.taken_at
        degraded = [name for name in SECTIONS
                    if not snap.sections_ok.get(name, True)]
        self._degraded = degraded
        if self._prev is None:
            if degraded:
                # The baseline waits for one whole read: priming
                # off a partial read would re-announce the missing
                # section's history as new movement next poll.
                return []
            self._prime(snap)
            self._prev = snap
            return []
        if degraded:
            snap = self._freeze_degraded(self._prev, snap, degraded)
        prev, self._prev = self._prev, snap
        started_before = set(self._announced_started)
        events: list[Event] = []
        events += self._queued_events(prev, snap)
        events += self._started_events(prev, snap)
        events += self._terminal_events(prev, snap)
        events += self._repeating_events(prev, snap, started_before)
        events += self._condition_events(snap)
        if self._sink is not None:
            for event in events:
                self._sink.append(event)
        return events

    @staticmethod
    def _freeze_degraded(prev: QueueSnapshot, snap: QueueSnapshot,
                         degraded: list[str]) -> QueueSnapshot:
        """Carry the last good read of each degraded section
        forward: a section that failed to read is frozen, never
        emptied, so nothing in it can phantom-vanish or flood back
        as catch-up movement when the read recovers."""
        merged = QueueSnapshot(
            taken_at=snap.taken_at,
            pending=snap.pending, running=snap.running,
            done=snap.done, staged=snap.staged,
            jobs=dict(snap.jobs), sections_ok=snap.sections_ok,
            pending_cpu=snap.pending_cpu, running_cpu=snap.running_cpu,
            chain_routes=snap.chain_routes, watch=snap.watch)
        for name in degraded:
            setattr(merged, name, getattr(prev, name))
            if name == "watch":
                # The watch record is a single document, not a
                # job set: the freeze carries it whole.
                continue
            for job_id in getattr(prev, name):
                if job_id in prev.jobs:
                    merged.jobs.setdefault(job_id, prev.jobs[job_id])
        return merged

    def _prime(self, snap: QueueSnapshot):
        """The baseline poll: record what already stands so its
        later transitions diff correctly, emitting nothing."""
        for entry in snap.staged.values():
            if entry.standing or entry.status == "dispatched":
                self._announced_queued.add(entry.id)
            if entry.job_id:
                self._announced_queued.add(entry.job_id)
        for job_id in snap.pending:
            self._announced_queued.add(job_id)
        for job_id in snap.running:
            self._announced_queued.add(job_id)
            self._announced_started.add(job_id)
        for job_id, result in snap.done.items():
            self._announced_queued.add(job_id)
            self._announced_started.add(job_id)
            self._announced_terminal.add(job_id + "@" + str(result.finished_at))
        self._idle = self._idle_condition(snap)
        self._verification_only = self._verification_condition(snap) is not None
        for entry in snap.staged.values():
            # Standing state emits nothing: a chain entry already
            # past its window at the baseline is primed silently.
            if self._chain_stall(snap, entry) is not None:
                self._chain_stalled.add(self._chain_episode(entry))

    # -- derivation -------------------------------------------------


    # -- standing conditions (edge-triggered) ------------------------


    # -- helpers ------------------------------------------------------


    def _event(self, type_, snap, job: JobRecord, *, occurred_at,
               source_key: str, refs: dict, summary: str,
               evidence: dict | None = None) -> Event:
        full_refs = {
            "job_id": job.id,
            "job_title": job.title,
            "issue": job.issue,
            "feeder_entry": job.feeder_entry,
            "job_class": classify_job(job, self._config),
            "priority": job.priority,
        }
        full_refs.update(refs)
        # The job itself, in the one nested form both
        # queues' publications carry (the heavy adapter's
        # standing shape): the serve composes the job's
        # resource row from it — its declared kind, its
        # submitter, its submit's own stamp. A movement
        # published without it composes a row with the
        # kind and the submitter standing empty (GR #2470).
        full_refs["job"] = {
            "id": job.id,
            "title": job.title,
            "kind": job.kind or "",
            "issue": job.issue or "",
            "created_at": job.created_at or "",
            "feeder_entry": (full_refs.get("feeder_entry")
                             or job.feeder_entry or ""),
            "submitted_by": job.submitted_by or "",
        }
        return make_event(
            type_,
            occurred_at=occurred_at,
            observed_at=snap.taken_at,
            provenance="observed",
            source_key=source_key,
            source_record=evidence or _job_evidence(job),
            ingress=INGRESS,
            sub_contact=self._config.sub_contacts.get(
                job.repo or "", ""),
            worker=job.submitted_by or "",
            repo=job.repo or "",
            refs=full_refs,
            summary=summary,
        )
