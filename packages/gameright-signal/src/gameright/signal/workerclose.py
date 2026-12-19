"""The closing derivation (GR #1419): an open worker record
whose work the board shows finished receives its closing
event in the journal, on the board reconciler's cycle.

The occasion is the census on GR #1419's face: desk workers
whose finish was never emitted stand open in the fold
forever — the work completed, its issue closed, and the
record dissolved only into the stale count, which is the
symptom's display, not a cure. The reconciler family
already carries its derivations in the journal rather than
on faces (GR #1368's flags); this module is the same form
for the worker lifecycle: on its cycle the reconciler reads
the standing state record (the fold's own output, the
#1260 form), finds the desk workers' open lifecycles whose
item the board shows closed or merged, and appends a
derived ``worker.finished`` for each — provenance
``derived``, ingress ``reconciler`` — keyed to the same
item and worker, so the fold closes the lifecycle by its
own matching, in the act, not by aging.

The stated form:

- **Candidates.** A worker record standing open, not a job
  holder (a job holder's standing comes from queue jobs and
  stands as designed — the correction on #1419's face), with
  a lifecycle whose last movement is a start, keyed by an
  item that is not a queue job. A ref-less lifecycle names
  no item the board can be asked about and is not a
  candidate: the derivation closes named work, it does not
  guess.
- **The board is the judge.** An item's state is read from
  the board by the caller (``state_of``: an issue's or a
  pull request's state, in the board's own words — OPEN,
  CLOSED, MERGED). Only CLOSED and MERGED derive a closing;
  an open item, or a state the read cannot name, derives
  nothing.
- **The closing event.** One per lifecycle, its source key
  the lifecycle's identity (desk, worker, item, and the
  lifecycle's start moment as the fold recorded it), so a
  cycle that re-derives a closing the journal already holds
  appends a duplicate the journal itself refuses — the
  derivation is idempotent across cycles and restarts.
- **Emission is the caller's act.** This module computes;
  the reconciler's cycle appends, in its write-before-
  deliver form, and reports the closings in its cycle's own
  record.
"""

from __future__ import annotations

from .envelope import Event, make_event

#: The derivation's marks on the events it builds.
PROVENANCE = "derived"
INGRESS = "reconciler"

#: Board states that derive a closing, in the board's own
#: words (an issue's CLOSED, a pull request's MERGED or
#: CLOSED).
CLOSING_STATES = frozenset({"CLOSED", "MERGED"})


def open_candidates(record: dict) -> list[dict]:
    """The closing derivation's candidates in a standing
    state record (the fold's served form): one entry per
    open, item-keyed, non-job lifecycle of a desk worker,
    carrying the desk, the worker, the item's key, repo,
    number and kind, and the lifecycle's start moment."""
    items = record.get("items") or {}
    workers = record.get("workers") or {}
    if isinstance(workers, dict):
        workers = workers.values()
    candidates: list[dict] = []
    for worker in workers:
        if not worker.get("open") or worker.get("jobHolder"):
            continue
        for key, lifecycle in (worker.get("lifecycles") or {}).items():
            if not key or lifecycle.get("last") != "worker started":
                continue
            item = items.get(key)
            if item is None or item.get("kind") == "job":
                continue
            candidates.append({
                "desk": worker.get("desk") or "",
                "worker": worker.get("name") or "",
                "item": key,
                "repo": item.get("repo") or "",
                "number": item.get("number"),
                "kind": item.get("kind") or "",
                "started_at": lifecycle.get("startedAt"),
            })
    return candidates


def closing_event(candidate: dict, board_state: str, now: float) -> Event:
    """One derived ``worker.finished`` closing a candidate's
    lifecycle: the finish that was never emitted, derived
    from the board's own showing."""
    desk = candidate["desk"]
    worker = candidate["worker"]
    item = candidate["item"]
    return make_event(
        "worker.finished",
        occurred_at=now,
        observed_at=now,
        provenance=PROVENANCE,
        source_key=(f"worker-close:{desk}:{worker}:{item}:"
                    f"{candidate.get('started_at')}"),
        source_record={"worker": worker, "desk": desk,
                       "issue_ref": item,
                       "board_state": board_state,
                       "form": "closing derivation — the board "
                               "shows the work finished and no "
                               "finish was emitted (GR #1419)"},
        ingress=INGRESS,
        sub_contact=desk,
        worker=worker,
        refs={"issue_ref": item, "derivation": "worker-close",
              "board_state": board_state},
        summary=(f"Worker {worker} closed by derivation on "
                 f"{item}: the board shows the work finished "
                 f"({board_state.lower()}) and no finish was "
                 f"emitted."),
    )


def derive_closings(record: dict, state_of, now: float) -> list[Event]:
    """The cycle's closing events for a standing record:
    every candidate whose item ``state_of`` reads closed or
    merged on the board. ``state_of(repo, number, kind)``
    returns the board's state word, or None where the read
    cannot name one — an unnamed state derives nothing."""
    events: list[Event] = []
    for candidate in open_candidates(record):
        state = state_of(candidate["repo"], candidate["number"],
                         candidate["kind"])
        if state in CLOSING_STATES:
            events.append(closing_event(candidate, state, now))
    return events


# ------------------------------------------------------------------
# The phantom-queued jobs (GR #1419, the census's third
# class): a gpu.job_queued the queue never progressed — its
# staged entry withdrawn, its job done under the queue's own
# record, or the queue holding no trace of it — stands
# queued in the fold forever, pinning its holder records
# open and filling the channel's staged list with dead
# entries. The same derivation cures it, judged by the live
# queue instead of the board: the terminal derivation was
# chosen over a visible aging because the fold already has
# the terminal form (a job's finished state) and the queue's
# own record is a positive showing — a withdrawn entry is
# the queue saying the job will never run, which is a
# terminal fact, not a silence to age. A dispatched entry is
# neither absent nor terminal — the queue handed the work
# to a job under another identity and records no link — so
# it derives nothing here; it stands named in the census
# until the queue's record turns or links it.
# ------------------------------------------------------------------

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
