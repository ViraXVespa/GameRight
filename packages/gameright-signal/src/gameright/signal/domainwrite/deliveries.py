from __future__ import annotations

"""**The addressed delivery's write** (GR #2269):
one row in ``deliveries``, addressed to the
enrolled surface or persona it names, its desk
the address's routing resolution — the desk the
addressed row's listeners read by. The egress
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
stands sender-less, as the machinery's own rows
do.

The row carries its addressee beside the sender
(GR #2271, slice 2: addressability by
enrollment): the enrolled surface or persona
key the delivery addresses — resolved against
the surfaces table here, refused whole when
the key does not stand enrolled, the row's desk
becoming the resolved row's desk, the routing
resolution the standing listeners key on. The
address is the write's only address (GR #2271,
slice 4: the crossing's end): the desk-addressed
write form — a desk named as the write's
address — stands retired, and no second form of
the write stands beside this one; a write naming
no addressee and answering no delivery refuses
whole. Standing rows written address-less before
the address stood stand as history, read by the
desk they carry. The write carries the
delivery's ask (GR #2448): what the delivery
asks its addressed surface to take up, in plain
words — no ask carries the notice form, a
delivery that asks for nothing and is filed
quietly by design.

The row may stand as a reply (GR #2271,
slice 3: the reply is a delivery): a return
addressed to the original delivery's sender,
carrying the original delivery's id in its refs
under the ``reply_to`` key — the answer standing
as its own delivery in the layer, presented in
the addressed surface's pending set as a
delivery, the card post the public record of an
exchange and no longer its channel. The reply's
address is derived here, from the original row,
never chosen by the reply's writer.

The address's resolution reads the relation's
mode (GR #2845, GR #2846): a mode is a
communication topology, and the routing reads
the mode, not the relation's existence alone.
Where the addressed instance stands in a
relation, the mode governs where the row
stands. A pseudo-desk instance's only contact
point is its primary: a delivery addressed to
it stands at the primary's contact, in the
primary's form — re-addressed to the primary's
key where the primary stands as a key, the
addressed instance carried in the refs under
the derived ``addressed_to`` key; resolved to
the primary's desk where the primary names a
desk, the desk's pending set being the contact.
A co-orchestrator subject takes the same
resolution for the routed kind alone — a
delivery carrying an ask, work for its side,
which goes through its orchestrator and is
taken up through it; a delivery carrying no
ask is communication, and the pair's
communication is direct, standing as addressed.
A reply's derived address passes through the
same resolution, as every derived address
does."""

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
    that does not stand enrolled is refused
    whole: no row is written. The refusal names
    the key as it was given."""


class UnanswerableDelivery(ValueError):
    """A reply's original delivery names no
    surface to answer to (GR #2271, slice 3): the
    reply stands addressed to the original
    delivery's sender, derived from its row — and
    an original standing as no row, or standing
    sender-less (carrying no surface to answer
    to), or an address named beside the reply that
    disagrees with the derived address, is refused
    whole: no row is written. Speech to the
    original's desk is not a reply."""


class UnaddressedDelivery(ValueError):
    """A delivery write names no address
    (GR #2271, slice 4: the crossing's end): a
    delivery's address is an enrolled surface or
    persona key, or the sender of the delivery it
    answers — a desk is the address's routing
    resolution, never an address, and the
    desk-addressed write form stands retired. A
    write naming neither an addressee nor a
    delivery it answers is refused whole: no row
    is written."""


#: The addressed delivery's write: the resolved
#: desk it stands in, the kind, the summary, the
#: ask, the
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


#: The reply's derivation (GR #2271, slice 3):
#: the original delivery's sender, read in the
#: write's own transaction — the reply's address
#: is the surface that spoke, standing on its row.
_ORIGINAL_SENDER = (
    "SELECT sender FROM deliveries WHERE id = %s"
)


#: The relation's read (GR #2845, GR #2846): the
#: addressed instance's desk-for relation, read
#: in the write's own transaction beside the
#: address's resolution — the mode the instance
#: stands in, and the primary it works for. A
#: surface standing in no relation reads no row
#: here, and its address resolves as it has.
_ADDRESS_RELATION = (
    "SELECT mode, primary_name FROM surface_relations"
    " WHERE subject_key = %s"
)


def write_delivery(db, kind: str, summary: str,
                   refs, sender: str | None = None,
                   ask: str | None = None,
                   addressee: str | None = None,
                   reply_to: int | None = None):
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
    Where none is named the write stands
    sender-less, as the machinery's own rows do.
    The ask (GR #2448) is what the delivery asks
    its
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
    enrolled raises UnenrolledAddress before any
    row stands. The write names no desk: the desk
    in the row is the address's resolution,
    derived here, and a write naming neither an
    addressee nor a reply raises
    UnaddressedDelivery before any row stands —
    the desk-addressed write form stands retired
    at the crossing's end (GR #2271, slice 4),
    and standing rows written address-less stand
    as history.

    The relation's routing (GR #2845, GR #2846)
    stands in the same resolution: where the
    addressed instance stands in a relation, its
    mode is read in the write's own transaction
    and governs the row's standing. A
    pseudo-desk address resolves through its
    primary — to the primary's key and desk
    where the primary stands as a key, the
    addressed instance standing in the refs
    under the derived ``addressed_to`` key (a
    derived value, standing over a caller-given
    value for that key, as the reply's link
    stands); to the primary's desk alone where
    the primary names a desk. A co-orchestrator
    address resolves the same way where the
    delivery carries an ask — the routed kind —
    and stands as addressed where it carries
    none. A routed write whose refs stand in a
    non-object form refuses whole, as a reply's
    does: the derived key stands in the refs'
    object form.

    The reply (GR #2271, slice 3) stands where
    reply_to names the delivery being answered:
    the original row is read in the write's own
    transaction and its sender becomes the
    reply's address, resolved by the standing
    address path above — the replier answers the
    surface that spoke, in its own name (its
    sender standing as slice 1 built it), and
    the refs the write is given gain the link:
    the ``reply_to`` key carrying the original's
    id, the derived value standing over a
    caller-given value for that key. An original
    standing as no row, an original standing
    sender-less, and an address named beside the
    reply that disagrees with the derived address
    each raise UnanswerableDelivery before any
    row stands; refs standing in a non-object
    form beside a named reply refuse whole, a
    named key needing the object form."""
    if reply_to is not None:
        original = db.execute(
            _ORIGINAL_SENDER, (int(reply_to),)).fetchone()
        if original is None:
            raise UnanswerableDelivery(
                f"the reply answers delivery "
                f"{int(reply_to)}, which stands as no "
                "row: a reply is addressed to the "
                "original delivery's sender, and a "
                "delivery that does not stand names no "
                "surface to answer to — the write "
                "refuses whole and no row stands")
        derived = original[0]
        if derived is None:
            raise UnanswerableDelivery(
                f"the reply answers delivery "
                f"{int(reply_to)}, which stands "
                "sender-less: a sender-less row "
                "carries no surface to answer to, and "
                "speech to its desk is not a reply — "
                "the write refuses whole and no row "
                "stands")
        if addressee is not None and addressee != derived:
            raise UnanswerableDelivery(
                f"the reply answers delivery "
                f"{int(reply_to)}, whose sender "
                f"{derived!r} is its address, and the "
                f"write names the address {addressee!r} "
                "beside it: the reply's address is "
                "derived from the original row, never "
                "chosen — the write refuses whole and "
                "no row stands")
        if not isinstance(refs, dict):
            raise UnanswerableDelivery(
                "the reply's refs stand in a "
                "non-object form, and the reply's link "
                "— the answered delivery's id under "
                "the reply_to key — stands in the "
                "refs' object form: the write refuses "
                "whole and no row stands")
        refs = {**refs, "reply_to": int(reply_to)}
        addressee = derived
    if addressee is None:
        raise UnaddressedDelivery(
            "the delivery names no address: a "
            "delivery's address is an enrolled "
            "surface or persona key, or the sender "
            "of the delivery it answers — a desk is "
            "the address's routing resolution, not "
            "an address, and the desk-addressed "
            "write form stands retired at the "
            "crossing's end (GR #2271, slice 4): "
            "the write refuses whole and no row "
            "stands")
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
    desk = resolved[0]
    relation = db.execute(
        _ADDRESS_RELATION, (addressee,)).fetchone()
    if relation is not None:
        mode, primary_name = relation
        # The routed kinds (GR #2845, GR #2846):
        # a pseudo-desk address routes whole, a
        # co-orchestrator address routes where
        # the delivery carries an ask — work for
        # its side — and stands as addressed
        # where it carries none, the pair's
        # communication being direct.
        if mode == "pseudo-desk" or (
                mode == "co-orchestrator" and ask):
            primary_row = db.execute(
                _ADDRESS_RESOLUTION,
                (primary_name,)).fetchone()
            if primary_row is not None:
                # The primary stands as a key: the
                # row stands at the primary's
                # contact, in the primary's form —
                # addressed to the primary, on the
                # primary's desk, the addressed
                # instance standing in the refs
                # under the derived key.
                if not isinstance(refs, dict):
                    raise ValueError(
                        "the routed delivery's refs"
                        " stand in a non-object form,"
                        " and the routed address —"
                        " the addressed instance,"
                        " under the addressed_to key"
                        " — stands in the refs'"
                        " object form: the write"
                        " refuses whole and no row"
                        " stands")
                refs = {**refs, "addressed_to": addressee}
                addressee = primary_name
                desk = primary_row[0]
            else:
                # The primary names a desk: the
                # desk's pending set is the
                # contact, and the row resolves
                # to it, the address standing as
                # written.
                desk = primary_name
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
