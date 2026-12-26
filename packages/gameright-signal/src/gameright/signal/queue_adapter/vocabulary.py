from __future__ import annotations
from ..queue_model import (
    HOST_TZ, PRODUCTIVE, UNCLASSIFIED, VERIFICATION, JobRecord,
    QueueConfig, QueueReadError, QueueSnapshot, ResultRecord,
    SECTIONS, StagedEntry, classify_job, epoch_of)


INGRESS = "gpu-queue"


JOB_QUEUED = "gpu.job_queued"


JOB_STARTED = "gpu.job_started"


JOB_FINISHED = "gpu.job_finished"


JOB_FAILED = "gpu.job_failed"


JOB_REPEATING = "gpu.job_repeating"


TENANT_IDLE = "gpu.tenant_idle"


TENANT_VERIFICATION_ONLY = "gpu.tenant_verification_only"


CHAIN_STALLED = "gpu.chain_stalled"


def _order_key(entry: StagedEntry):
    """The feeder's staged order: priority descending, then FIFO."""
    return (-(entry.priority or 0), entry.staged_at or "", entry.id)


def _short(title: str, limit: int = 90) -> str:
    title = " ".join(str(title).split())
    return title if len(title) <= limit else title[: limit - 1] + "…"


def _job_evidence(job: JobRecord) -> dict:
    """The source record an event about this job rests on."""
    return {"job": {k: job.raw.get(k) for k in
                    ("id", "title", "kind", "issue",
                     "created_at", "feeder_entry")}}
