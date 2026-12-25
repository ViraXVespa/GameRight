from __future__ import annotations
from .. import workerset
from ..envelope import Event, make_event
from .corrections import (
    _job_keys, _standing_keys, _all_keys, _result_for, _terminal_event, _retraction_event,
)
from .model import (
    DIVERGED, RETRACTED, QUEUE_UNREADABLE, QUEUE_READABLE, INGRESS, RETRACT_AFTER,
    FigDivergence, FigcheckEvaluation,
)
from ..queue_adapter import INGRESS as QUEUE_INGRESS
from ..queue_model import (
    JobRecord, QueueConfig, QueueReadError, classify_job, epoch_of,
)


def evaluate_figcheck(*, record: dict, journal_total: int,
                      journal_window: int, runtime_records,
                      queue_source, now: float,
                      config: QueueConfig | None = None,
                      grace: float = workerset.GRACE_SECONDS
                      ) -> FigcheckEvaluation:
    """Compare each served figure in ``record`` against its
    primary. ``journal_total`` / ``journal_window`` are the
    pass's own journal reads; ``runtime_records`` the runtime
    source's worker records; the queue source is any source
    of queue snapshots. A queue read that fails marks its
    figures unreadable and earns no correction — the pass
    names the failure and retracts nothing on a guess."""
    config = config or QueueConfig()
    evaluation = FigcheckEvaluation()
    counts = record.get("counts") or {}

    # -- the worker set, against the runtime's live seats --
    # A runtime read the caller could not take stands as None:
    # the figure is not compared this cycle — its primary is
    # unreadable, and no value is derived in its place.
    standing = workerset.standing_from_record(record)
    live = workerset.live_from_workers(runtime_records or [], now)
    worker_divs = workerset.compare(standing, live, now, grace=grace) \
        if runtime_records is not None else []
    if worker_divs:
        canon = workerset.canonical_ids(
            [w.name for w in standing] + [s.worker_id for s in live])
        evaluation.divergences.append(FigDivergence(
            figure="workers",
            derived={"count": counts.get("workers"),
                     "standing": sorted({w.name for w in standing})},
            primary={"count": len({canon[s.worker_id] for s in live}),
                     "live": sorted({s.worker_id for s in live})},
            detail="; ".join(d.detail for d in worker_divs),
        ))

    # -- the journal figure, against the journal's own count --
    journal = record.get("journal") or {}
    if journal.get("total") != journal_total or \
            journal.get("window") != journal_window:
        evaluation.divergences.append(FigDivergence(
            figure="journal",
            derived={"total": journal.get("total"),
                     "window": journal.get("window")},
            primary={"total": journal_total, "window": journal_window},
            detail=(f"the journal node's count reads "
                    f"{journal.get('total')} over a window of "
                    f"{journal.get('window')}; the journal's own "
                    f"count stands at {journal_total} over a "
                    f"window of {journal_window}"),
        ))

    # -- the queue figures, against the queue's snapshot --
    try:
        if queue_source is None:
            raise QueueReadError("no queue source is configured")
        snap = queue_source.snapshot()
    except QueueReadError as exc:
        evaluation.queue_state = "unreadable"
        evaluation.queue_error = str(exc)
        for figure in ("gpu.tenant", "jobHolders"):
            evaluation.divergences.append(FigDivergence(
                figure=figure,
                derived=(record.get("gpu") or {}).get("tenant")
                if figure == "gpu.tenant" else counts.get("jobHolders"),
                primary=f"unreadable: {exc}",
                detail=(f"the queue read failed ({exc}); the "
                        f"figure's primary is unreadable and no "
                        f"value is derived in its place"),
            ))
        return evaluation
    evaluation.snapshot = snap

    gpu = record.get("gpu") or {}
    standing_keys = _standing_keys(snap)
    running_keys: set[str] = set()
    for job in snap.running.values():
        running_keys |= _job_keys(job)
    derived_tenant = gpu.get("tenant")
    if derived_tenant is None:
        tenant_diverges = bool(running_keys)
    else:
        tenant_diverges = derived_tenant not in running_keys
    if tenant_diverges:
        evaluation.divergences.append(FigDivergence(
            figure="gpu.tenant",
            derived=derived_tenant,
            primary=sorted(running_keys) or None,
            detail=(f"the served tenant reads "
                    f"{derived_tenant or 'none'}; the queue's "
                    f"running set reads "
                    f"{sorted(running_keys) or 'none'}"),
        ))

    held = sorted({
        item[4:] if item.startswith("job:") else item
        for worker in (record.get("workers") or {}).values()
        if worker.get("jobHolder")
        for item in (worker.get("items") or [])
        if isinstance(item, str) and item.startswith("job:")
    })
    unheld = [key for key in held if key not in standing_keys]
    if unheld:
        evaluation.divergences.append(FigDivergence(
            figure="jobHolders",
            derived={"count": counts.get("jobHolders"), "jobs": held},
            primary={"standing": sorted(standing_keys)},
            detail=(f"job holders stand over "
                    f"{', '.join(unheld)}, which the queue's "
                    f"snapshot does not hold queued or running"),
        ))

    # -- the corrections the queue figures earn --
    all_keys = _all_keys(snap)
    for key, job in sorted((gpu.get("jobs") or {}).items()):
        if job.get("status") not in ("queued", "running"):
            continue
        result = _result_for(snap, key)
        if result is not None:
            evaluation.corrections.append(
                _terminal_event(snap, key, job, result, config))
            continue
        if key not in all_keys:
            last_ms = job.get("startedAt") or job.get("queuedAt") or 0
            if last_ms and now - last_ms / 1000.0 > RETRACT_AFTER:
                evaluation.corrections.append(
                    _retraction_event(key, job, now))
    return evaluation
