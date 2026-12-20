"""The standing figure reconciliation pass (GR #1539–#1542).

The chain-derivation census of 2026-12-20 found the served
record's figures diverging from their primaries across four
families, reconciled against those primaries by nothing: a
worker standing twice under two ids, job holders counted
over jobs the queue had already closed, a GPU tenant standing
as running ten hours after the queue closed it, and the
journal node's count reading its window as its length.

The derivations' cures stand in the fold and the view. This
module is the watch over them: on the deployment's own cycle
it compares each served figure against its primary derivation
— the runtime's live seat record for the worker set, the
queue's own snapshot for the job holders and the GPU tenant,
the journal's own count for the journal figure — and a
divergence becomes a journal event of its own
(``reconcile.diverged``, naming the figure, the derived
value, and the primary value), so divergence is a signal its
consumer reads as it happens, not a census finding. The
pass's own health stands in the record like every other
unit's: one ``trigger.fired`` receipt per cycle for the
``figure-reconciler`` trigger, delivered when divergences or
corrections stand, quiet when every figure agrees.

For the queue figures the pass also carries the correction:
a job the record holds open that the queue's snapshot holds
terminal earns the queue adapter's own terminal event (the
adapter's source key, so the adapter's later derivation of
the same terminal dedupes to one), and a job the record holds
open that no queue record anywhere names earns a
``gpu.job_retracted`` once its last journal movement stands
older than the retraction age — a job younger than that may
simply not have been read into the snapshot yet, and the
pass retracts nothing on a guess.

A figure whose primary cannot be read is named, never
improvised around: a failed queue read marks the tenant and
the holders *unreadable* (a ``gpu.queue_unreadable`` event
stands in the journal, and the fold's read of the channel
follows it until a ``gpu.queue_readable`` lands), and the
workers and journal figures compare only against reads the
pass actually took.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

from . import workerset
from .envelope import Event, make_event
from .queue_adapter import INGRESS as QUEUE_INGRESS
from .queue_model import (
    JobRecord, QueueConfig, QueueReadError, classify_job, epoch_of,
)

#: The divergence event: one per figure per distinct state,
#: its source key carrying the fingerprint, so a standing
#: divergence re-derived next cycle dedupes at the journal
#: and a changed one fires afresh.
DIVERGED = "reconcile.diverged"
RETRACTED = "gpu.job_retracted"
QUEUE_UNREADABLE = "gpu.queue_unreadable"
QUEUE_READABLE = "gpu.queue_readable"
TRIGGER = "figure-reconciler"
INGRESS = "figcheck"

#: The retraction age: a record-standing job with no queue
#: record anywhere is retracted only once its last journal
#: movement stands older than this. The queue's reads cycle
#: in minutes; an hour is far past any read's lag, and the
#: census's ghost stood ten hours.
RETRACT_AFTER = 3600.0


@dataclass
class FigDivergence:
    """One figure's divergence: the figure, the served
    (derived) value, the primary value, and the reading in
    words. The fingerprint is the judged state, in the flag
    family's discipline: a changed state is a new firing."""

    figure: str
    derived: object
    primary: object
    detail: str
    fingerprint: str = ""

    def __post_init__(self) -> None:
        if not self.fingerprint:
            text = "|".join([
                self.figure,
                json.dumps(self.derived, sort_keys=True, default=str),
                json.dumps(self.primary, sort_keys=True, default=str),
            ])
            self.fingerprint = hashlib.sha1(
                text.encode("utf-8")).hexdigest()[:12]


@dataclass
class FigcheckEvaluation:
    """One cycle's reading: the divergences standing, the
    correction events the queue figures earned, and the queue
    read's own state (``readable`` / ``unreadable``)."""

    divergences: list[FigDivergence] = field(default_factory=list)
    corrections: list[Event] = field(default_factory=list)
    queue_state: str = "readable"
    queue_error: str = ""
    snapshot: object = None

    @property
    def outcome(self) -> str:
        return "delivered" if (self.divergences or self.corrections) \
            else "quiet"


# ------------------------------------------------------------------
# The queue snapshot's indexes: a record job key is a feeder
# entry where a movement carries one, else the job id — the
# snapshot is indexed under both forms, as the fold keys it.
# ------------------------------------------------------------------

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


# ------------------------------------------------------------------
# The comparison, pure over its reads.
# ------------------------------------------------------------------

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


# ------------------------------------------------------------------
# The cycle's events.
# ------------------------------------------------------------------

def divergence_event(divergence: FigDivergence, now: float) -> Event:
    """One ``reconcile.diverged`` for a standing divergence:
    the figure, the derived value, and the primary value
    carried in its refs (the envelope's stored record), with
    the reading whole in its source record."""
    return make_event(
        DIVERGED,
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=f"reconcile:{divergence.figure}:{divergence.fingerprint}",
        source_record={
            "figure": divergence.figure,
            "derived": divergence.derived,
            "primary": divergence.primary,
            "detail": divergence.detail,
            "fingerprint": divergence.fingerprint,
        },
        ingress=INGRESS,
        refs={"figure": divergence.figure,
              "derived": divergence.derived,
              "primary": divergence.primary,
              "fingerprint": divergence.fingerprint},
        summary=(f"Figure reconciliation: {divergence.figure} "
                 f"diverges — {divergence.detail} (GR #1539)."),
    )


def queue_unreadable_event(error: str, now: float) -> Event:
    """The queue read's failure, standing in the journal: the
    fold's channel read follows it (the tenant is unknown,
    never idle) until a readable read lands."""
    return make_event(
        QUEUE_UNREADABLE,
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=f"gpu-queue:unreadable:{int(now // 3600)}",
        source_record={"error": error},
        ingress=INGRESS,
        refs={"error": error},
        summary=(f"GPU queue unreadable: {error} — the "
                 f"channel's tenant is unknown, not idle "
                 f"(GR #1541)."),
    )


def queue_readable_event(now: float) -> Event:
    """The queue read's recovery, closing an unreadable stand."""
    return make_event(
        QUEUE_READABLE,
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=f"gpu-queue:readable:{int(now // 60)}",
        source_record={"recovered": True},
        ingress=INGRESS,
        refs={},
        summary="GPU queue readable: the read recovered (GR #1541).",
    )


def health_event(evaluation: FigcheckEvaluation, now: float) -> Event:
    """The pass's own health, in the trigger family's form:
    one receipt per cycle for the figure-reconciler trigger —
    delivered when divergences or corrections stand, quiet
    when every figure agrees."""
    outcome = evaluation.outcome
    if evaluation.queue_state == "unreadable":
        detail = (f"the queue read failed: {evaluation.queue_error}; "
                  f"its figures stand unreadable this cycle")
    elif evaluation.divergences or evaluation.corrections:
        detail = (f"{len(evaluation.divergences)} divergence(s), "
                  f"{len(evaluation.corrections)} correction(s) "
                  f"this cycle")
    else:
        detail = "every served figure agrees with its primary"
    return make_event(
        "trigger.fired",
        occurred_at=now,
        observed_at=now,
        provenance="reported",
        source_key=f"trigger:{TRIGGER}:{int(now // 60)}",
        source_record={"trigger": TRIGGER, "outcome": outcome,
                       "detail": detail},
        ingress=INGRESS,
        refs={"trigger": TRIGGER, "outcome": outcome,
              "detail": detail},
        summary=(f"Figure reconciler: {outcome} — {detail}."),
    )


def figcheck_events(evaluation: FigcheckEvaluation, *, now: float,
                    previous_queue_state: str | None = None
                    ) -> list[Event]:
    """The cycle's whole emission: the corrections, one
    divergence event per standing divergence, the queue
    read's own standing (its failure, or its recovery after
    one), and the pass's health receipt."""
    events: list[Event] = list(evaluation.corrections)
    events.extend(divergence_event(d, now)
                  for d in evaluation.divergences)
    if evaluation.queue_state == "unreadable":
        events.append(queue_unreadable_event(evaluation.queue_error, now))
    elif previous_queue_state == "unreadable":
        events.append(queue_readable_event(now))
    events.append(health_event(evaluation, now))
    return events
