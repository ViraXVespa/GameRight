"""The waiting desk's record (GR #2316).

A desk that is blocked on a card records the wait here:
the blocked card, the blocker, and the desk. The
blocker's close, or the block's clearing, reads that
desk off the beginning's wake and writes the delivery
the egress already inboxes. A card that does not stand
in the domain layer is refused, and nothing is written.
The caller owns the transaction.
"""

from __future__ import annotations

import json
import re

from .. import domainwake

_REF = re.compile(r"([^/\s]+)/([^#\s]+)#(\d+)")
_SURFACE = "github issue_dependencies blocked_by_added"


def parse_issue_ref(text: str):
    """``OWNER/REPO#N``, or None when the text is not that."""
    match = _REF.fullmatch(str(text or "").strip())
    if match is None:
        return None
    return match.group(1), match.group(2), int(match.group(3))


def _lookup(db, ref: str):
    parsed = parse_issue_ref(ref)
    if parsed is None:
        return None
    owner, name, number = parsed
    row = db.execute(
        "SELECT i.id FROM issues i"
        " JOIN repositories r ON r.id = i.repository_id"
        " WHERE r.owner = %s AND r.name = %s AND i.number = %s",
        (owner, name, number),
    ).fetchone()
    return None if row is None else int(row[0])


class CardMissing(LookupError):
    """A card named in the wait does not stand in the layer."""


def record_blocked_wait(db, issue_ref: str, blocker_ref: str,
                        desk: str) -> int:
    """Record ``desk`` as waiting on ``issue_ref`` until
    ``blocker_ref`` closes. Returns the blocker-card wake
    id. Raises :class:`CardMissing` when either card does
    not stand. Commits nothing."""
    member = _lookup(db, issue_ref)
    blocker = _lookup(db, blocker_ref)
    if member is None or blocker is None:
        missing = issue_ref if member is None else blocker_ref
        raise CardMissing(
            f"{missing} does not stand in the domain layer"
            " — the wait is not recorded")
    if member == blocker:
        raise ValueError("a card does not block itself")
    db.execute(
        "UPDATE issues SET blocked_by = %s WHERE id = %s",
        (blocker, member),
    )
    parsed = parse_issue_ref(issue_ref)
    blocking = parse_issue_ref(blocker_ref)
    assert parsed is not None and blocking is not None
    rows = db.execute(
        "SELECT id, refs FROM wake_entries"
        " WHERE kind = %s AND issue_id = %s"
        " AND disposition IS NULL"
        " AND refs->>'surface' = %s"
        " ORDER BY id",
        (domainwake.KIND_BLOCKER_CARD, member, _SURFACE),
    ).fetchall()
    waiting = {
        "repo": f"{parsed[0]}/{parsed[1]}",
        "number": parsed[2],
        "blocked_by_repo": f"{blocking[0]}/{blocking[1]}",
        "blocked_by_number": blocking[2],
        "surface": _SURFACE,
        "waiting_desk": desk,
    }
    if rows:
        wake_id = int(rows[-1][0])
        current = rows[-1][1]
        if not isinstance(current, dict):
            current = {}
        current = dict(current)
        current.update(waiting)
        db.execute(
            "UPDATE wake_entries SET refs = %s WHERE id = %s",
            (json.dumps(current, sort_keys=True), wake_id),
        )
        return wake_id
    member_ref = f"{parsed[0]}/{parsed[1]}#{parsed[2]}"
    blocker_text = f"{blocking[0]}/{blocking[1]}#{blocking[2]}"
    return domainwake.record_wake(
        db, domainwake.KIND_BLOCKER_CARD,
        f"{member_ref} stands blocked by {blocker_text} — entered",
        issue_id=member,
        refs=waiting,
    )
