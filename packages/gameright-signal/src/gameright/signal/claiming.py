"""Claiming at the trigger (GR #1729): the claim as a
derivation of the journal, managed through SQL
notifications.

The design of record (the Author's answer to GR #1716's
Question 6, verbatim): "Claiming should happen
programmatically when a journal event triggers work on an
issue. If you're keeping a separate claims ledger, that's
illogical. Claims can be managed entirely through SQL
notifications. If you can't do that currently, you can
and should."

What stands here is that design, in the journal's own
machinery:

- **The trigger is the append.** The journal event that
  triggers work on an issue is the worker's start — a
  ``worker.started`` event naming the issue and the
  worker. When such an event is appended, the claim is
  effected in the append's own transaction, by the
  standing projection (``standing.project`` calls
  :func:`claim_change` and :func:`apply_change`): no
  hand-invoked gate, no claim comment to parse, no token
  to carry. The worker's closing movements —
  ``worker.finished``, ``worker.departed``,
  ``worker.died`` — release the hold in the same form.
  History's ``claim.taken`` / ``claim.released`` events
  (appended by the retired hand act, and derived by the
  GitHub adapter from the boards' claim comments and
  labels) fold under the same rules, so a journal
  primed from its whole log derives the claims its
  record actually carries — the derivation is one, over
  the one source. A claim event names its holder in its
  worker field (the appended form) or its refs' author
  (the observed comment form); the label form names
  none, and its hold stands unnamed, as the old table
  also recorded it.
- **The standing claim is a projection row, not a
  ledger.** ``standing_claims`` stands in the journal's
  own database beside the other standing rows: one row
  per held issue — repo, number, the holding worker,
  its desk, the door its start named, when it was taken
  and at which seq. A take by a second worker while a
  hold stands does not displace the holder: the first
  live hold stands, and the collision stands in the log
  where it happened. A release by a worker who does not
  hold the issue changes nothing.
- **Management is by SQL notification.** On a Postgres
  journal, an append that changes claim standing issues
  ``pg_notify`` on this module's channel
  (:data:`CLAIMS_CHANNEL`) in the append transaction,
  beside the journal channel's own notify, with the
  denominated payload :func:`notice_payload` states; a
  consumer LISTENs through
  ``PostgresJournal.subscribe_claims`` and reads the
  derived rows the notice names. On a SQLite journal —
  the default — there is no server to notify across
  processes: the derivation is identical (same rules,
  same transaction), and the journal notifies its
  in-process listeners (``SqliteJournal.add_claim_listener``)
  after the append commits; a consumer in another
  process reads the derived rows, as SQLite consumers
  already read this journal's standing state. The bound
  is the backends' own, stated where the Postgres store
  states it for its channel: push is Postgres's form;
  SQLite's consumers poll the read. The claim itself —
  the derivation — is backend-identical; only the push
  differs.
- **The JSONL store carries no derivation.** It is the
  export/interchange form and stands no standing
  projection at all; its claims answer folds the log
  through :func:`fold_claims` when a reader asks, and
  no claim stands projected for it between asks.

The pieces this design retires stand named in
``docs/signal.md``: the typed claims table (a second
ledger, fed by parsing claim comments at the boundary),
the hand claim gate (the assignment-form acts of
``gameright status claim``, with their journal-append
leg and its token), and the windowed claims fold the
composed read used to ship.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from .statefold import item_ref, norm_type

#: The Postgres channel claim changes NOTIFY on — one
#: channel per journal, beside the journal's own
#: (``journal_postgres.NOTIFY_CHANNEL``). A payload on
#: this channel is one claim change, in
#: :func:`notice_payload`'s denominated form.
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


def notice_payload(change: ClaimChange) -> str:
    """The denominated NOTIFY payload for one claim
    change: a compact JSON object naming the movement —
    the issue, the worker, the action, and the seq of
    the event that effected it — so a woken consumer
    reads the derived rows for exactly what moved."""
    return json.dumps(
        {
            "repo": change.repo,
            "number": change.number,
            "worker": change.worker,
            "action": change.action,
            "seq": int(change.seq),
            "at": change.at,
        },
        sort_keys=True, separators=(",", ":"),
    )


@dataclass(frozen=True)
class ClaimNotice:
    """One claim-change notice, parsed — the payload of
    :func:`notice_payload` as a consumer receives it."""

    repo: str
    number: int
    worker: str
    action: str
    seq: int
    at: float

    @classmethod
    def from_payload(cls, payload: str) -> "ClaimNotice | None":
        try:
            data = json.loads(payload)
            return cls(
                repo=str(data["repo"]),
                number=int(data["number"]),
                worker=str(data["worker"]),
                action=str(data["action"]),
                seq=int(data["seq"]),
                at=float(data["at"]),
            )
        except (ValueError, KeyError, TypeError):
            return None


def fold_claims(events) -> list[dict]:
    """The standing claims a whole event sequence
    derives, folded in seq order — the derivation as a
    pure read, for a store that stands no projection
    (the JSONL form) and for tests. ``events`` is an
    iterable of (seq, envelope dict) pairs or of
    envelope dicts alone. Returns rows in
    :func:`read_claims`' shape."""
    rows: dict[tuple[str, int], dict] = {}
    for item in events:
        if isinstance(item, tuple):
            seq, event = item
        else:
            seq, event = 0, item
        change = claim_change(event)
        if change is None:
            continue
        key = (change.repo, change.number)
        if change.action == "taken":
            held = rows.get(key)
            if held is not None and held["worker"] != change.worker:
                continue
            rows[key] = {
                "repo": change.repo,
                "number": change.number,
                "worker": change.worker,
                "desk": change.desk,
                "door": change.door,
                "taken_at": change.at,
                "taken_seq": int(seq),
            }
        else:
            held = rows.get(key)
            if held is not None and held["worker"] == change.worker:
                del rows[key]
    return [rows[key] for key in sorted(rows)]


def read_claims(c) -> list[dict]:
    """Every standing claim row, as dicts — the derived
    read the serve composes and the typed store's
    holders answer from (``c`` is the standing
    projection's DB shim over the journal's database)."""
    rows = c.all(
        "SELECT repo, number, worker, desk, door, taken_at, taken_seq"
        " FROM standing_claims ORDER BY repo, number"
    )
    return [
        {
            "repo": str(r[0]),
            "number": int(r[1]),
            "worker": str(r[2]),
            "desk": str(r[3]),
            "door": str(r[4]),
            "taken_at": float(r[5]),
            "taken_seq": int(r[6]),
        }
        for r in rows
    ]
