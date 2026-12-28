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
stands sender-less, the crossing's form.

The row carries its addressee beside the sender
(GR #2271, slice 2: addressability by
enrollment): the enrolled surface or persona
key the delivery addresses — resolved against
the surfaces table here, refused whole when
the key does not stand enrolled, the row's desk
becoming the resolved row's desk, the routing
resolution the standing listeners key on. A
write naming no addressee addresses its desk
directly, as it did before the address stood —
the crossing's form. The write carries the
delivery's ask (GR #2448): what the delivery
asks its addressed surface to take up, in plain
words — no ask carries the notice form, a
delivery that asks for nothing and is filed
quietly by design."""

import json


class UnenrolledSender(ValueError):
    """A delivery's named sender does not stand
    enrolled (GR #2271, slice 1): the sender is a
    surfaces-table key, never free text, and a key
    that does not stand enrolled — no surfaces row
    behind it, or its row standing unenrolled — is
    refused whole: no row is written. The refusal
    names the key as it was given."""


class UnenrolledAddress(ValueError):
    """A delivery's named address does not stand
    enrolled (GR #2271, slice 2): the address is a
    surfaces-table key — an enrolled surface's, or
    an enrolled persona's, its stamp standing by
    its host surface's presentation — and a key
    that does not stand enrolled, or whose
    resolution disagrees with a desk named beside
    it, is refused whole: no row is written. The
    refusal names the key as it was given."""


#: The addressed delivery's write: the desk it
#: addresses, the kind, the summary, the ask, the
#: refs as JSON, and the sender and addressee
#: where they stand — the consumers' insert,
#: standing as the write side's own act.
_DELIVERY_WRITE = (
    "INSERT INTO deliveries (desk, kind, summary, ask, refs,"
    " sender, addressee)"
    " VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id"
)


#: The sender's resolution (GR #2271, slice 1):
#: the key stands enrolled when its surfaces row
#: stands with enrolled_at standing — the
#: registry's own read of enrolled (GR #2406).
_SENDER_ENROLLED = (
    "SELECT enrolled_at FROM surfaces WHERE key = %s"
)


#: The address's resolution (GR #2271, slice 2):
#: the addressed key's row carries the desk the
#: machinery resolves it to — the routing
#: resolution — and its enrollment standing, read
#: the same way as the sender's.
_ADDRESS_RESOLUTION = (
    "SELECT desk, enrolled_at FROM surfaces WHERE key = %s"
)


def write_delivery(db, desk: str | None, kind: str, summary: str,
                   refs, sender: str | None = None,
                   ask: str | None = None,
                   addressee: str | None = None):
    """Write one addressed delivery and read the
    row back as the act's evidence: (id, desk,
    kind, summary, refs, delivered_at, sender,
    ask, addressee) — the row standing in the
    resolved desk's pending set, delivered_at None until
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
    None carries the notice form.

    The addressee (GR #2271, slice 2) stands in
    the row as the surfaces-table key the
    delivery addresses: where one is named, it is
    resolved in the write's own transaction — the
    key must stand as a row with its enrollment
    standing (a persona's stamp stands by its
    host surface's presentation) — and the row's
    desk becomes the resolved row's desk, the
    routing resolution. A key that does not stand
    enrolled, and a desk named beside the address
    that disagrees with the resolution, each
    raise UnenrolledAddress before any row
    stands. Where no address is named the write
    addresses its desk directly, as it did before
    the address stood — the crossing's form, its
    row address-less."""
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
    if addressee is not None:
        resolved = db.execute(
            _ADDRESS_RESOLUTION, (addressee,)).fetchone()
        if resolved is None or resolved[1] is None:
            raise UnenrolledAddress(
                f"the address {addressee!r} does not stand "
                "enrolled: a delivery's address is a "
                "surfaces-table key standing enrolled — a "
                "surface's key, or a persona's, its stamp "
                "standing by its host surface's presentation "
                "— and this key does not: the write refuses "
                "whole and no row stands")
        if desk is not None and desk != resolved[0]:
            raise UnenrolledAddress(
                f"the address {addressee!r} resolves to desk "
                f"{resolved[0]!r}, and the write names desk "
                f"{desk!r} beside it: the address is the "
                "authority and its resolution is the desk — "
                "the write refuses whole and no row stands")
        desk = resolved[0]
    if desk is None:
        raise ValueError(
            "the delivery names neither an address nor a "
            "desk: an addressed write names the enrolled "
            "key it addresses, a desk-form write the desk "
            "— one of the two stands on every write")
    row = db.execute(
        _DELIVERY_WRITE,
        (desk, kind, summary, ask,
         json.dumps(refs, sort_keys=True), sender, addressee),
    ).fetchone()
    return db.execute(
        "SELECT id, desk, kind, summary, refs, delivered_at,"
        " sender, ask, addressee FROM deliveries WHERE id = %s",
        (row[0],),
    ).fetchone()
