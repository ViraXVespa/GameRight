from __future__ import annotations
import json
from dataclasses import dataclass
from .changes import ClaimChange, claim_change


def notice_payload(change: ClaimChange) -> str:
    """The stated NOTIFY payload for one claim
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
