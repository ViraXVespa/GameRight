from __future__ import annotations

from ..envelope import Event, make_event
from ..queue_adapter import INGRESS as QUEUE_INGRESS
from ..queue_model import (
    JobRecord, QueueConfig, classify_job, epoch_of,
)
from .model import RETRACTED, INGRESS


def _job_keys(job) -> set[str]:
    keys = {job.id}
    if job.feeder_entry:
        keys.add(job.feeder_entry)
    return keys


def _standing_keys(snap) -> set[str]:
    keys: set[str] = set()
    for section in (snap.pending, snap.running,
                    snap.pending_cpu, snap.running_cpu):
        for job in section.values():
            keys |= _job_keys(job)
    return keys


def _all_keys(snap) -> set[str]:
    keys = _standing_keys(snap)
    for job_id, result in snap.done.items():
        keys.add(job_id)
        job = snap.jobs.get(job_id)
        if job is not None:
            keys |= _job_keys(job)
    for entry in snap.staged.values():
        keys.add(entry.id)
        if entry.job_id:
            keys.add(entry.job_id)
    return keys


def _result_for(snap, key: str):
    """The snapshot's terminal result for a record job key,
    or None: the done section read under the key's own forms."""
    for job_id, result in snap.done.items():
        if key == job_id:
            return result
        job = snap.jobs.get(job_id)
        if job is not None and key in _job_keys(job):
            return result
    return None


def _terminal_event(snap, key: str, record_job: dict, result,
                    config: QueueConfig) -> Event:
    """The queue adapter's own terminal event for a job the
    record still holds open (GR #1540/#1541): the adapter's
    form and source key, derived by the pass from the same
    snapshot record, so the adapter's later derivation of
    this terminal dedupes against it at the journal."""
    job = snap.jobs.get(result.job_id) or JobRecord(
        id=key, title=record_job.get("title") or key,
        submitted_by=None, kind=None, created_at=None,
        issue=record_job.get("issue"),
        feeder_entry=record_job.get("feederEntry"), raw={})
    kind = "gpu.job_finished" if result.succeeded else "gpu.job_failed"
    refs = {
        "job_id": job.id,
        "job_title": job.title,
        "issue": job.issue,
        "feeder_entry": job.feeder_entry,
        "job_class": classify_job(job, config),
        "priority": job.priority,
        "result_status": result.status,
        "exit_code": result.exit_code,
        "reason": result.reason,
        "staged_next": None,
        "staging_owner": config.staging_owner or None,
        "correction": "figure-reconciler",
    }
    return make_event(
        kind,
        occurred_at=epoch_of(result.finished_at, snap.taken_at),
        observed_at=snap.taken_at,
        provenance="observed",
        source_key=f"gpu-queue:job:{job.id}:result:{result.finished_at}",
        source_record={
            "job_id": job.id, "result_status": result.status,
            "exit_code": result.exit_code, "reason": result.reason,
            "started_at": result.started_at,
            "finished_at": result.finished_at,
            "correction": "figure-reconciler",
        },
        ingress=QUEUE_INGRESS,
        sub_contact=config.sub_contacts.get(job.repo or "", ""),
        worker=job.submitted_by or "",
        repo=job.repo or "",
        refs=refs,
        summary=(f"GPU job {'finished' if result.succeeded else 'failed'}: "
                 f"{job.title} — the terminal the figure "
                 f"reconciliation derived from the queue's own "
                 f"record (GR #1540)."),
    )


def _retraction_event(key: str, record_job: dict, now: float) -> Event:
    """One ``gpu.job_retracted`` for a job the record holds
    open that no queue record anywhere names (GR #1541)."""
    return make_event(
        RETRACTED,
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=f"gpu-queue:job:{key}:retracted",
        source_record={"job_id": key, "correction": "no-queue-record"},
        ingress=INGRESS,
        refs={"job_id": key,
              "feeder_entry": record_job.get("feederEntry"),
              "correction": "no-queue-record"},
        summary=(f"GPU job retracted: {record_job.get('title') or key} "
                 f"— the record holds it open and no queue record "
                 f"anywhere names it (GR #1541)."),
    )
