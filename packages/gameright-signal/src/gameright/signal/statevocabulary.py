"""The served state's vocabulary: the words the standing
record and its readers share.

Re-homed whole from the retired state fold's vocabulary
and desk naming (GR #2699): the fold that ran over the
journal is gone — the serve composes the state document
from the domain layer's reads — but the served shape's
own terms stand, and the layer's readers and writers
share them from here: the state document's envelope
name, its staleness bound, the served event's shape, the
movement types' normalization, and the desks' standing
names. The fold's own machinery (its lifecycle matching,
its series and figures, its item derivation) retired
with it.
"""
from __future__ import annotations
import re
from .envelope import Event
from .lines import served_fields


#: The state document's envelope: the form name every
#: /state answer carries.
STATE_ENVELOPE = "signaling-state/1"


#: The stale age (GR #1365): an open desk worker whose last
#: movement stands more than this many seconds behind the
#: record's head moment — the latest movement the standing
#: window carries — no longer counts as running. It stands
#: in the record marked stale, visibly aged on the page,
#: and the counts carry it beside the running figure
#: (``workersStale``), never inside it. The weighing: the
#: longest silence a live seat has shown between its own
#: movements is some forty minutes (measured over the
#: 2026-12-19 window, seat by seat); two hours stands
#: three times that, and the witness finding's entries
#: stood nine to eleven hours. A shorter age would age
#: real work mid-flight; a longer one repeats the finding.
#: The age is the count's backstop, not a verdict on the
#: seat: the workerset family's flag (GR #1285, its grace
#: minutes with the runtime's own record behind it)
#: remains the reconciliation path for the entry itself,
#: and a movement landing on a stale worker un-ages it in
#: the next record — the mark is a read of the present,
#: never a sentence on the past.
STALE_AGE_SECONDS = 7200.0


def served_event(event: Event, seq: int | None = None) -> dict:
    """One event as a served item: the envelope's fields, with
    the derivation's viewer-line fields standing in place of
    the stored authored field. An item that carries a line
    carries ``line`` and ``line_source``; an item that carries
    none carries neither — the stored envelope's bare ``line``
    field (the authored input, empty for most events) is an
    intake shape, not a served one. Where the serving read
    knows the event's sequence it rides as ``seq`` — the
    cursor the delta gather stands on (GR #1223); a read
    that cannot name one (the tail route's shape is its own)
    serves none."""
    data = event.to_dict()
    fields = served_fields(event)
    if fields:
        data.update(fields)
    else:
        data.pop("line", None)
    if not data.get("label"):
        data.pop("label", None)
    if not data.get("phase"):
        data.pop("phase", None)
    if not data.get("door"):
        data.pop("door", None)
    if seq is not None:
        data["seq"] = seq
    return data


def norm_type(t) -> str:
    """The page's normType: lowercased, dot/underscore runs
    become spaces, and a leading "gpu " (the channel's prefix,
    not the movement's) reads past."""
    n = re.sub(r"[._]+", " ", str(t or "").lower()).strip()
    if n.startswith("gpu "):
        n = n[4:]
    return n


#: The desk names the record carried before the naming rule
#: (GR #1367): the desks' names are their repos' names, and
#: "HQ"/"hub" retire. The record is append-only — historical
#: rows keep the stamps their sources wrote — so a retired
#: stamp reads as the standing name, and one desk never
#: stands as two. "Orchestrator" is the same seam from the
#: other side: the root's desk is Main Chat, and an
#: emission keyed by the root's role name folds to it.
_DESK_ALIASES = {
    "DepthDriver HQ": "DepthDriver",
    "WDB hub": "WhatDwellsBelow",
    "WhatDwellsBelow hub": "WhatDwellsBelow",
    "Orchestrator": "Main Chat",
}


def desk_name(name):
    """A desk name in its standing form: a retired stamp
    read as its standing name, any other name as written."""
    if not name:
        return name
    return _DESK_ALIASES.get(name, name)
