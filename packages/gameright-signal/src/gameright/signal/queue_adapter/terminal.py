from __future__ import annotations
from ..envelope import Event, make_event
from ..queue_model import (
    HOST_TZ, PRODUCTIVE, UNCLASSIFIED, VERIFICATION, JobRecord,
    QueueConfig, QueueReadError, QueueSnapshot, ResultRecord,
    SECTIONS, StagedEntry, classify_job, epoch_of)
from .vocabulary import JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_REPEATING, JOB_STARTED, _job_evidence, _short


class QueueTerminal:
    def _terminal_events(self, prev, snap) -> list[Event]:
        events = []
        for job_id, result in snap.done.items():
            stamp = job_id + "@" + str(result.finished_at)
            if stamp in self._announced_terminal:
                continue
            self._announced_terminal.add(stamp)
            job = snap.jobs.get(job_id) or JobRecord(
                id=job_id, title=result.raw.get("title", job_id),
                submitted_by=result.raw.get("submitted_by"),
                kind=result.raw.get("kind"), created_at=None,
                raw=result.raw)
            # The catch-up chain: a job first seen already done
            # emits the movement the polls missed, in source order.
            if job_id not in self._announced_queued:
                self._announced_queued.add(job_id)
                events.append(self._event(
                    JOB_QUEUED, snap, job,
                    occurred_at=epoch_of(job.created_at
                                         or result.started_at,
                                         snap.taken_at),
                    source_key=f"gpu-queue:job:{job_id}:queued",
                    refs={"queue_surface": "done", "catch_up": True},
                    summary=f"GPU job queued: {_short(job.title)} "
                            f"(first seen done; chain completed)"))
            if job_id not in self._announced_started:
                self._announced_started.add(job_id)
                events.append(self._event(
                    JOB_STARTED, snap, job,
                    occurred_at=epoch_of(result.started_at,
                                         snap.taken_at),
                    source_key=f"gpu-queue:job:{job_id}:started",
                    refs={"catch_up": True},
                    summary=f"GPU job started: {_short(job.title)} "
                            f"(first seen done; chain completed)"))
            kind = JOB_FINISHED if result.succeeded else JOB_FAILED
            events.append(self._event(
                kind, snap, job,
                occurred_at=epoch_of(result.finished_at, snap.taken_at),
                source_key=f"gpu-queue:job:{job_id}:result:"
                           f"{result.finished_at}",
                refs={"result_status": result.status,
                      "exit_code": result.exit_code,
                      "reason": result.reason,
                      "staged_next": self._staged_next(snap),
                      "staging_owner":
                          self._config.staging_owner or None},
                evidence={"job": _job_evidence(job)["job"],
                          "result": {k: result.raw.get(k) for k in
                                     ("id", "status", "exit_code",
                                      "reason", "started_at",
                                      "finished_at")}},
                summary=(f"GPU job {'finished' if result.succeeded else 'failed'}: "
                         f"{_short(job.title)}"
                         + ("" if result.succeeded
                            else f" ({result.status}"
                                 + (f": {result.reason}" if result.reason else "")
                                 + ")"))))
        return events

    def _repeating_events(self, prev, snap, started_before) -> list[Event]:
        """A job id running again after a terminal record is the
        restart-loop pattern (the 2026-12-09 wedge): named once per
        recurrence, not once per poll.

        The rule is deliberately strict, so the runner's own move
        window (result written, job file not yet out of running)
        cannot false-fire it: the job must stand in this snapshot's
        running set, have been absent from the previous snapshot's
        running set, carry a terminal record, and have been
        announced started before this poll — a job that finished
        and restarted entirely inside one poll gap is caught at
        its next recurrence instead, and a loop by definition
        recurs."""
        events = []
        for job in snap.running.values():
            prior = snap.done.get(job.id)
            if (prior is not None
                    and job.id not in prev.running
                    and job.id in started_before):
                stamp = job.id + "@repeat@" + str(prior.finished_at)
                if stamp not in self._announced_terminal:
                    self._announced_terminal.add(stamp)
                    events.append(self._event(
                        JOB_REPEATING, snap, job,
                        occurred_at=epoch_of(job.started_at,
                                             snap.taken_at),
                        source_key=f"gpu-queue:job:{job.id}:repeating:"
                                   f"{prior.finished_at}",
                        refs={"prior_result_status": prior.status,
                              "prior_finished_at": prior.finished_at},
                        summary=f"GPU job repeating: {_short(job.title)} "
                                f"is running again after a "
                                f"{prior.status} finish"))
        return events
