from __future__ import annotations

"""**The addressed delivery's write** (GR #2269):
one row in ``deliveries``, addressed to a desk
identity by the desk that sends it. The egress
listener's pending set reads the table by desk —
but until this write stood, the table's only
writers were consumers deriving their own rows,
and a desk with a notice for another desk had no
machinery route: five charges to the Grok desks
stand hand-written into the table by a desk's
hand (rows 913, 1028, 1111, 1323, 1354), a hand
in a mechanical path in a configuration the
Author ruled fully supported. This module holds
only the write, in the consumers' own shape —
the same insert, the same refs form — so the
row a desk addresses stands indistinguishable
from the rows the machinery derives, and the
read layer's presentation trigger wakes the
listener on the insert as it does on any
deliveries change. The caller owns the
transaction.

The row carries its sender (GR #2271, slice 1:
the sender stands in the row): the surface
speaking, as a surfaces-table key — resolved
from the caller's enrolled identity by the
caller, and resolved against the surfaces
table here, refused whole when the key does
not stand enrolled. A write naming no sender
stands sender-less, the crossing's form. The
write carries the delivery's ask (GR #2448):
what the delivery asks its addressed surface
to take up, in plain words — no ask carries
the notice form, a delivery that asks for
nothing and is filed quietly by design."""

import json


class UnenrolledSender(ValueError):
    """A delivery's named sender does not stand
    enrolled (GR #2271, slice 1): the sender is a
    surfaces-table key, never free text, and a key
    that does not stand enrolled — no surfaces row
    behind it, or its row standing unenrolled — is
    refused whole: no row is written. The refusal
    names the key as it was given."""


#: The addressed delivery's write: the desk it
#: addresses, the kind, the summary, the ask, the
#: refs as JSON, and the sender where one stands
#: — the consumers' insert, standing as the write
#: side's own act.
_DELIVERY_WRITE = (
    "INSERT INTO deliveries (desk, kind, summary, ask, refs, sender)"
    " VALUES (%s, %s, %s, %s, %s, %s) RETURNING id"
)


#: The sender's resolution (GR #2271, slice 1):
#: the key stands enrolled when its surfaces row
#: stands with enrolled_at standing — the
#: registry's own read of enrolled (GR #2406).
_SENDER_ENROLLED = (
    "SELECT enrolled_at FROM surfaces WHERE key = %s"
)


def write_delivery(db, desk: str, kind: str, summary: str,
                   refs, sender: str | None = None,
                   ask: str | None = None):
    """Write one addressed delivery and read the
    row back as the act's evidence: (id, desk,
    kind, summary, refs, delivered_at, sender,
    ask) — the row standing in the addressed
    desk's pending set, delivered_at None until
    its listener's ack marks it. The caller owns
    the transaction — the write stands or falls
    with the caller's commit, in the write side's
    standing form.

    The sender (GR #2271, slice 1) stands in the
    row as a surfaces-table key: where one is
    named, it is resolved against the surfaces
    table in the write's own transaction and a
    key that does not stand enrolled raises
    UnenrolledSender before any row stands.
    Where none is named the write stands as it
    did before the sender stood — the crossing's
    form, its row sender-less. The ask (GR
    #2448) is what the delivery asks its
    addressed surface to take up, in plain words;
    None carries the notice form."""
    if sender is not None:
        enrolled = db.execute(
            _SENDER_ENROLLED, (sender,)).fetchone()
        if enrolled is None or enrolled[0] is None:
            raise UnenrolledSender(
                f"the sender {sender!r} does not stand "
                "enrolled: a delivery's sender is a "
                "surfaces-table key standing enrolled, "
                "and this key does not — the write "
                "refuses whole and no row stands")
    row = db.execute(
        _DELIVERY_WRITE,
        (desk, kind, summary, ask,
         json.dumps(refs, sort_keys=True), sender),
    ).fetchone()
    return db.execute(
        "SELECT id, desk, kind, summary, refs, delivered_at,"
        " sender, ask FROM deliveries WHERE id = %s",
        (row[0],),
    ).fetchone()
