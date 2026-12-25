from __future__ import annotations
from dataclasses import dataclass
from ..statefold import item_ref, norm_type


#: The Postgres channel claim changes NOTIFY on — one
#: channel per journal, beside the journal's own
#: (``journal_postgres.NOTIFY_CHANNEL``). A payload on
#: this channel is one claim change, in
#: :func:`notice_payload`'s stated form.
CLAIMS_CHANNEL = "gameright_claims"


#: The normalized kinds that take a claim: the design's
#: trigger (a worker's start on an issue) and history's
#: form (the retired act's appended event).
_TAKE_KINDS = frozenset({"worker started", "claim taken"})


#: The normalized kinds that release the holder's claim:
#: the worker lifecycle's closes, and history's form.
_RELEASE_KINDS = frozenset({
    "worker finished", "worker departed", "worker died",
    "claim released",
})


@dataclass(frozen=True)
class ClaimChange:
    """One claim movement the derivation effects: a take
    or a release of one issue by one worker, at the
    moment and seq of the event that triggered it."""

    action: str  # "taken" | "released"
    repo: str
    number: int
    worker: str
    desk: str
    door: str
    at: float
    seq: int = 0

    def as_dict(self) -> dict:
        return {
            "action": self.action,
            "repo": self.repo,
            "number": self.number,
            "worker": self.worker,
            "desk": self.desk,
            "door": self.door,
            "at": self.at,
            "seq": self.seq,
        }


def claim_change(event: dict) -> ClaimChange | None:
    """The claim movement one envelope effects, or None.

    Pure over the envelope dict: the same rules judge an
    event at append, at prime, and in a fold, so the
    three derivations are one derivation. An event
    effects a movement only when it names an issue (the
    fold's item ref, in its issue form) and a worker to
    hold or release it.
    """
    kind = norm_type(event.get("type"))
    if kind in _TAKE_KINDS:
        action = "taken"
    elif kind in _RELEASE_KINDS:
        action = "released"
    else:
        return None
    refs = event.get("refs") or {}
    worker = str(event.get("worker") or "")
    if not worker and kind in ("claim taken", "claim released"):
        # The board-derived claim events name their holder
        # in the refs' author (the comment forms), or in no
        # place at all (the label form, whose hold the old
        # table also recorded unnamed): the worker field is
        # the act-appended form's place, the author is the
        # observed form's, and an unnamed hold stands as an
        # unnamed hold. A worker lifecycle event without its
        # worker names no one and effects nothing.
        worker = str(refs.get("author") or "")
    if not worker and kind not in ("claim taken", "claim released"):
        return None
    ref = item_ref(event)
    if not ref or ref.get("kind") != "issue":
        return None
    number = ref.get("number")
    if not number:
        return None
    at = event.get("occurred_at")
    return ClaimChange(
        action=action,
        repo=str(ref.get("repo") or ""),
        number=int(number),
        worker=worker,
        desk=str(event.get("sub_contact") or ""),
        door=str(refs.get("door") or ""),
        at=float(at) if isinstance(at, (int, float)) else 0.0,
    )


def apply_change(c, change: ClaimChange, seq: int) -> bool:
    """Apply one change to the standing_claims rows, in
    the caller's transaction (``c`` is the standing
    projection's DB shim). Returns whether standing
    changed — the notification the append owes is for a
    change, not for an event that moved nothing.

    A take stands the row when the issue stands unheld
    or held by the same worker (a re-start refreshes its
    own hold); a take over another worker's live hold
    leaves the row — the first live hold stands, and the
    collision stands in the log. A release clears the
    row only when the releasing worker is its holder.
    """
    row = c.one(
        "SELECT worker FROM standing_claims"
        " WHERE repo = ? AND number = ?",
        (change.repo, change.number),
    )
    if change.action == "taken":
        if row is not None and str(row[0]) != change.worker:
            return False
        c.exec(
            "INSERT INTO standing_claims"
            " (repo, number, worker, desk, door, taken_at, taken_seq)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT (repo, number) DO UPDATE SET"
            " worker = excluded.worker, desk = excluded.desk,"
            " door = excluded.door, taken_at = excluded.taken_at,"
            " taken_seq = excluded.taken_seq",
            (
                change.repo, change.number, change.worker,
                change.desk, change.door, change.at, int(seq),
            ),
        )
        return True
    if row is None or str(row[0]) != change.worker:
        return False
    c.exec(
        "DELETE FROM standing_claims WHERE repo = ? AND number = ?",
        (change.repo, change.number),
    )
    return True
