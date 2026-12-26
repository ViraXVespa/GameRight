from __future__ import annotations
from ..envelope import Event, make_event
from ..queue_model import (
    HOST_TZ, PRODUCTIVE, UNCLASSIFIED, VERIFICATION, JobRecord,
    QueueConfig, QueueReadError, QueueSnapshot, ResultRecord,
    SECTIONS, StagedEntry, classify_job, epoch_of)
from .vocabulary import JOB_QUEUED, JOB_STARTED, _order_key, _short


class QueueJobs:
    def _queued_events(self, prev, snap) -> list[Event]:
        events = []
        for entry in sorted(snap.staged.values(), key=_order_key):
            if entry.standing and entry.id not in self._announced_queued:
                self._announced_queued.add(entry.id)
                events.append(self._event(
                    JOB_QUEUED, snap, entry.as_job(),
                    occurred_at=epoch_of(entry.staged_at, snap.taken_at),
                    source_key=f"gpu-queue:entry:{entry.id}:staged",
                    refs={"queue_surface":
                          self._config.staged_surface,
                          "feeder_entry": entry.id},
                    summary=f"GPU job queued: {_short(entry.title)} "
                            f"(staged in the "
                            f"{self._config.staged_surface_prose})"))
            elif (entry.status == "dispatched"
                    and entry.id not in self._announced_queued):
                # Staged and dispatched inside one poll gap: the
                # queueing still happened, and is announced once,
                # here, so its job file is never re-announced.
                self._announced_queued.add(entry.id)
                if entry.job_id:
                    self._announced_queued.add(entry.job_id)
                events.append(self._event(
                    JOB_QUEUED, snap, entry.as_job(),
                    occurred_at=epoch_of(entry.staged_at, snap.taken_at),
                    source_key=f"gpu-queue:entry:{entry.id}:staged",
                    refs={"queue_surface":
                          self._config.staged_surface,
                          "feeder_entry": entry.id, "catch_up": True},
                    summary=f"GPU job queued: {_short(entry.title)} "
                            f"(staged in the "
                            f"{self._config.staged_surface_prose}; "
                            f"first seen dispatched)"))
        for job in snap.pending.values():
            if job.id in self._announced_queued:
                continue
            if job.feeder_entry and job.feeder_entry in self._announced_queued:
                # The feeder entry's queued event already carried
                # this movement; the job file is its dispatch.
                self._announced_queued.add(job.id)
                continue
            self._announced_queued.add(job.id)
            events.append(self._event(
                JOB_QUEUED, snap, job,
                occurred_at=epoch_of(job.created_at, snap.taken_at),
                source_key=f"gpu-queue:job:{job.id}:queued",
                refs={"queue_surface": "direct"},
                summary=f"GPU job queued: {_short(job.title)} "
                        f"(submitted directly)"))
        return events

    def _started_events(self, prev, snap) -> list[Event]:
        events = []
        for job in snap.running.values():
            if job.id not in self._announced_started:
                self._announced_started.add(job.id)
                if job.id not in self._announced_queued:
                    # First seen already running: complete the
                    # chain so the queueing is on the record too.
                    self._announced_queued.add(job.id)
                    events.append(self._event(
                        JOB_QUEUED, snap, job,
                        occurred_at=epoch_of(job.created_at
                                             or job.started_at,
                                             snap.taken_at),
                        source_key=f"gpu-queue:job:{job.id}:queued",
                        refs={"queue_surface": "running",
                              "catch_up": True},
                        summary=f"GPU job queued: {_short(job.title)} "
                                f"(first seen running; chain completed)"))
                events.append(self._event(
                    JOB_STARTED, snap, job,
                    occurred_at=epoch_of(job.started_at, snap.taken_at),
                    source_key=f"gpu-queue:job:{job.id}:started",
                    refs={},
                    summary=f"GPU job started: {_short(job.title)}"))
        return events

    def _staged_next(self, snap) -> str | None:
        """What the staging actuator would submit next: the head
        standing staged entry, else the head pending job."""
        standing = [e for e in snap.staged.values() if e.standing]
        if standing:
            return sorted(standing, key=_order_key)[0].id
        if snap.pending:
            return sorted(snap.pending.values(),
                          key=lambda j: (-(j.priority or 0),
                                         j.created_at or "", j.id))[0].id
        return None
