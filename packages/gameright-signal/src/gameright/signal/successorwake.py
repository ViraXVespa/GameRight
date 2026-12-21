"""The staffing consumer's successor feed (issue #1309).

A ``worker.finished`` event wakes the owning desk carrying
the desk's declared next item. The declaration is GR
#1187's, read by ``assigner.read_declaration`` — this feed
does not invent a grammar. A declaration that names the
pool's standing-order record carries the head the caller
gathered with ``parse_standing_order``. A declaration that
names an issue or an action carries that target. No
declaration, an explicit terminal, or a trigger other than
the finish plans no wake from this feed.
"""

from __future__ import annotations

from .assigner import read_declaration
from .staffingwake import (
    FALLBACK_DESK, Wake, _identity,
)

#: The feed name on the wake's refs.
FEED_SUCCESSOR = "successor"


def _desk(event: dict, owner: str) -> tuple[str, bool]:
    desk = (event.get("sub_contact") or "").strip()
    if desk:
        return desk, True
    refs = event.get("refs") or {}
    desk = (refs.get("desk") or "").strip()
    if desk:
        return desk, True
    owner = (owner or "").strip()
    if owner:
        return owner, True
    return FALLBACK_DESK, False


def _carried(declaration, standing_head) -> str | None:
    target = (declaration.target or "").strip()
    if not target:
        return None
    trigger = declaration.trigger or ""
    if trigger and trigger != "on-finish":
        return None
    queue = "standing order" in target.lower()
    if queue:
        if standing_head is None:
            return None
        return f"the standing order's head, #{int(standing_head)}"
    return target


def plan_successor_wake(event: dict, *, face_texts=None,
                        standing_head=None) -> Wake | None:
    """The successor wake for one finished worker, or None.

    ``face_texts`` is the finished issue's face (body, then
    comments), the same order ``read_declaration`` reads.
    ``standing_head`` is the standing order's first
    assignable entry when the caller has read it. Neither
    is invented here."""
    if (event.get("type") or "") != "worker.finished":
        return None
    if face_texts is None:
        return None
    declaration = read_declaration(list(face_texts))
    if declaration is None or declaration.terminal:
        return None
    carried = _carried(declaration, standing_head)
    if not carried:
        return None
    desk, attributed = _desk(event, declaration.owner)
    summary = (event.get("summary") or "").strip()
    summary = (f"{summary}; the declared next item is {carried}"
               if summary else
               f"Worker finished; the declared next item is {carried}")
    if not attributed:
        summary += " (unattributed — no desk denominates the finish; routed to main)"
    refs = {
        "source_type": "worker.finished",
        "source_event": event.get("event_id") or "",
        "source_key": event.get("source_key") or "",
        "successor": carried,
        "successor_owner": declaration.owner or "",
        "successor_trigger": declaration.trigger or "",
    }
    return Wake(feed=FEED_SUCCESSOR, desk=desk, attributed=attributed,
                summary=summary, refs=refs,
                source_key=f"staffing-wake:{_identity(event)}")
