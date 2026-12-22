"""The Resource Monitor's read (GR #1726): the fold over the
resource queue system's own carriage.

The queue system (``resourcequeue.py``) journals its lifecycle
as it moves; this module is the monitor face a consumer pulls
at start — a prepared view over the journal's ``resource.*``
events, not a re-read of the queues' record files. The fold is
a pure function of the events, in journal order: a queued event
waits, a started event holds the resource, a terminal event
(finished, failed) frees it and stands as the resource's last
outcome, a refused event stands as the last refusal. A movement
the fold cannot place (a started with no queued before it —
the carriage's earlier half stands outside the read window)
still states what it states: the tenant is the latest started
job no terminal event has freed.

The snapshot names its own basis — the events folded and the
journal they were read from — so a short read names itself
against the whole, as the claims read does.
"""

from __future__ import annotations

# The fold's words are the event types' own: a job queued,
# started, finished, failed, or was refused.
_KIND_BY_TYPE = {
    "resource.job_queued": "queued",
    "resource.job_started": "started",
    "resource.job_finished": "finished",
    "resource.job_failed": "failed",
    "resource.job_refused": "refused",
}
TERMINAL = ("finished", "failed")


def _empty(resource: str) -> dict:
    return {
        "resource": resource,
        "tenant": None,
        "waiting": [],
        "counts": {},
        "last_terminal": None,
        "last_refusal": None,
    }


def fold_resources(events) -> dict[str, dict]:
    """Fold journal events into each resource's current state.
    Non-resource events pass by. Returns {resource: state}."""
    states: dict[str, dict] = {}
    for event in events:
        kind = _KIND_BY_TYPE.get(event.type)
        if kind is None:
            continue
        refs = event.refs or {}
        resource = refs.get("resource", "")
        job = refs.get("job", "")
        if not resource or not job:
            continue
        state = states.setdefault(resource, _empty(resource))
        state["counts"][kind] = state["counts"].get(kind, 0) + 1
        if kind == "queued":
            if job not in state["waiting"]:
                state["waiting"].append(job)
        elif kind == "started":
            if job in state["waiting"]:
                state["waiting"].remove(job)
            state["tenant"] = job
        elif kind in TERMINAL:
            if job in state["waiting"]:
                state["waiting"].remove(job)
            if state["tenant"] == job:
                state["tenant"] = None
            state["last_terminal"] = {
                "job": job, "outcome": kind, "at": event.occurred_at,
            }
        elif kind == "refused":
            state["last_refusal"] = {
                "job": job, "reason": refs.get("reason", ""), "at": event.occurred_at,
            }
    return states


def monitor_snapshot(journal, resource: str = "") -> dict:
    """The prepared view: read the journal's resource events
    and fold them. With ``resource`` named, the snapshot
    carries that resource alone (an absent resource folds to
    its empty state — nothing has moved on it in the read)."""
    events = []
    seq = 1
    while True:
        result = journal.read(from_seq=seq, limit=4096)
        if not result.events:
            break
        events.extend(event for _, event in result.events)
        seq = result.events[-1][0] + 1
        if len(result.events) < 4096:
            break
    states = fold_resources(events)
    if resource:
        states = {resource: states.get(resource, _empty(resource))}
    return {
        "resources": states,
        "events_folded": len(events),
        "basis": "the journal's resource.* events, folded in order",
    }


def render_snapshot(snapshot: dict) -> list[str]:
    lines = []
    for name in sorted(snapshot["resources"]):
        state = snapshot["resources"][name]
        tenant = state["tenant"] or "idle"
        waiting = ", ".join(state["waiting"]) or "none"
        lines.append(f"{name}: tenant {tenant} — waiting {waiting}")
        if state["last_terminal"]:
            term = state["last_terminal"]
            lines.append(f"{name}: last {term['outcome']} — {term['job']}")
        if state["last_refusal"]:
            lines.append(f"{name}: last refusal — {state['last_refusal']['reason']}")
    lines.append(f"folded {snapshot['events_folded']} journal events")
    return lines
