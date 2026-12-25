from __future__ import annotations
import datetime
import re


#: A forked item is the session's own iff its invariant stamp
#: stands at or after the session's birth, inside this epsilon
#: (the reader build's stated grain, #951).
OWN_EPSILON = 2.0


#: The handoff header's status words, normalized onto the
#: store's vocabulary (the reader build's specimen table).
STATUS_WORDS = {"complete": "completed", "completed": "completed",
                "done": "completed", "errored": "errored",
                "failed": "errored", "interrupted": "interrupted",
                "cancelled": "interrupted"}


def _epoch_of(ts: str) -> float:
    return datetime.datetime.fromisoformat(ts).timestamp()


_HANDOFF_WORKER = re.compile(r"worker_agent_id:\s*([0-9a-f-]{36})")


_HANDOFF_STATUS = re.compile(r"worker_agent_status:\s*(\w+)")


_HANDOFF_DONE = re.compile(
    r"worker_completed_at_utc:\s*([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z?)")


def _parse_handoff(text: str) -> dict | None:
    """The handoff header's three fields, or None where the
    text carries no handoff. The terminal handoff's update_kind
    names its receiver (coordinator_completion in a root's
    transcript, worker_completion in a worker-parent's); the
    header's fields are the same in both."""
    if "coordinator_completion" not in text[:800] \
            and "worker_completion" not in text[:800]:
        return None
    head = text[:1200]
    worker = _HANDOFF_WORKER.search(head)
    status = _HANDOFF_STATUS.search(head)
    if not worker or not status:
        return None
    completed = None
    done = _HANDOFF_DONE.search(head)
    if done:
        try:
            completed = _epoch_of(done.group(1).replace("Z", "+00:00"))
        except Exception:
            completed = None
    return {"worker": worker.group(1),
            "status": STATUS_WORDS.get(status.group(1), status.group(1)),
            "completed_at": completed}
