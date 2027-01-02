from __future__ import annotations
import json
from datetime import datetime, timezone
from ..githubadapter import (
    CLAIM_LABEL,
    CLAIM_VIA_LABEL,
    AdapterConfig,
    parse_ts,
)


#: The domain layer's state-change channel: one channel
#: for state changes, the claims movement carried on the
#: claims channel beside it — the design's two-channel
#: pattern, stated by name.
DOMAIN_CHANNEL = "gameright_domain"


#: The claims channel: the channel claim movements
#: NOTIFY on, as the write side fires them and the
#: consumers stand on them. Its payload is
#: :func:`claim_payload`'s stated form. (The channel's
#: constant stood in the retired claiming derivation
#: until GR #2699 re-homed it here, beside the state
#: channel it stands paired with.)
CLAIMS_CHANNEL = "gameright_claims"


#: The population's own action word: the deliveries the
#: corpus landing synthesizes from standing state carry
#: this word in place of an event's (GR #3121). A
#: reconciliation is not an event — the landing states
#: what already stands, it does not occasion it — and
#: the judgments that read a delivery as an event
#: exclude the word by name. It is defined once, here,
#: where both faces read it: the population that speaks
#: it and the write side that judges it.
RECONCILED_ACTION = "reconciled"


#: The resource queues the schema stands: the Resource
#: Monitor's one system, two entries (GR #1726), named
#: as the schema's CHECK names them.
RESOURCE_QUEUES = ("gpu", "heavy-cpu")


def domain_payload(table: str, row_id: int, key: str) -> str:
    """The stated NOTIFY payload for one state
    change: a compact JSON object naming the table, the
    row's id, and the row's natural name — a key, never
    the record, in the journal channel's own form."""
    return json.dumps(
        {"table": table, "id": int(row_id), "key": key},
        sort_keys=True, separators=(",", ":"),
    )


def claim_payload(repo: str, number: int, worker: str,
                  action: str, at: float) -> str:
    """The stated NOTIFY payload for one claim
    movement on the domain layer: the issue, the worker,
    the action, and the movement's moment — the claims
    channel's own form, minus the sequence number the
    retired derivation carried and this layer does not: its
    movements are rows, and the notice names the row's
    movement so a woken consumer re-reads the row."""
    return json.dumps(
        {"repo": repo, "number": int(number), "worker": worker,
         "action": action, "at": float(at)},
        sort_keys=True, separators=(",", ":"),
    )


def _ts(epoch: float) -> datetime:
    return datetime.fromtimestamp(float(epoch), timezone.utc)


def _stamp(value) -> datetime | None:
    """A GitHub ISO stamp (or an epoch) as the datetime
    the columns carry; None where the value states no
    moment."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return _ts(value)
    return _ts(parse_ts(str(value)))


def _field(event, name: str):
    """One field of an envelope event, in either of its
    standings: the Event object's attribute, or the
    envelope dict's key."""
    if isinstance(event, dict):
        return event.get(name)
    return getattr(event, name, None)
