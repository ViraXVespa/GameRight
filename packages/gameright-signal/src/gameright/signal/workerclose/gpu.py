from __future__ import annotations
from ..envelope import Event, make_event
from .board import INGRESS, PROVENANCE


#: Queue states that derive a terminal closing, in the
#: queue read's own words: the job stands in the queue's
#: done, its staged entry stands withdrawn, or the queue
#: holds no trace of it in any section.
TERMINAL_QUEUE_STATES = frozenset({"done", "staged-withdrawn", "absent"})


def queued_candidates(record: dict) -> list[dict]:
    """The terminal derivation's candidates in a standing
    state record: every GPU job the fold holds at queued —
    it never started — carrying its id, title, class, issue,
    feeder entry, and queued moment."""
    gpu = record.get("gpu") or {}
    candidates: list[dict] = []
    for job in (gpu.get("jobs") or {}).values():
        if job.get("status") != "queued":
            continue
        candidates.append({
            "id": job.get("id") or "",
            "title": job.get("title") or "",
            "cls": job.get("cls") or "",
            "issue": job.get("issue") or "",
            "feeder_entry": job.get("feederEntry"),
            "queued_at": job.get("queuedAt"),
        })
    return candidates


def gpu_closing_event(candidate: dict, queue_state: str,
                      now: float) -> Event:
    """One derived ``gpu.job_finished`` closing a phantom
    queue record: the terminal movement the queue's own
    record already shows, derived into the journal so the
    fold ends the job by its own matching."""
    job_id = candidate["id"]
    refs = {"job_id": job_id,
            "job_title": candidate["title"],
            "job_class": candidate["cls"],
            "issue": candidate["issue"],
            "derivation": "gpu-close",
            "queue_state": queue_state}
    if candidate.get("feeder_entry"):
        refs["feeder_entry"] = candidate["feeder_entry"]
    return make_event(
        "gpu.job_finished",
        occurred_at=now,
        observed_at=now,
        provenance=PROVENANCE,
        source_key=f"gpu-close:{job_id}:{candidate.get('queued_at')}",
        source_record={"job_id": job_id,
                       "title": candidate["title"],
                       "queue_state": queue_state,
                       "form": "terminal derivation — the live "
                               "queue shows the job terminal or "
                               "absent and it never progressed "
                               "in the journal (GR #1419)"},
        ingress=INGRESS,
        refs=refs,
        summary=(f"GPU job {candidate['title'] or job_id} closed "
                 f"by derivation: the live queue shows it "
                 f"{queue_state} and it never progressed."),
    )


def derive_gpu_closings(record: dict, queue_state_of,
                        now: float) -> list[Event]:
    """The cycle's terminal events for a standing record:
    every queued candidate the live queue shows terminal or
    absent. ``queue_state_of(candidate)`` returns the queue
    read's state word for the job, or None where the read
    cannot name one — an unnamed state derives nothing, and
    a failed queue read (its sections not ok) is the
    caller's refusal to judge, never an absence."""
    events: list[Event] = []
    for candidate in queued_candidates(record):
        state = queue_state_of(candidate)
        if state in TERMINAL_QUEUE_STATES:
            events.append(gpu_closing_event(candidate, state, now))
    return events
