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
