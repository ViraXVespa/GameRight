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
transaction. The write carries the delivery's
ask (GR #2448): what the delivery asks its
addressed surface to take up, in plain words —
no ask carries the notice form, a delivery that
asks for nothing and is filed quietly by
design."""

import json


#: The addressed delivery's write: the desk it
#: addresses, the kind, the summary, the refs as
#: JSON — the consumers' insert, standing as the
#: write side's own act.
_DELIVERY_WRITE = (
    "INSERT INTO deliveries (desk, kind, summary, ask, refs)"
    " VALUES (%s, %s, %s, %s, %s) RETURNING id"
)


def write_delivery(db, desk: str, kind: str, summary: str,
                   refs, ask: str | None = None):
    """Write one addressed delivery and read the
    row back as the act's evidence: (id, desk,
    kind, summary, ask, refs, delivered_at) — the
    row standing in the addressed desk's pending
    set, delivered_at None until its listener's
    ack marks it. The ask is what the delivery
    asks its addressed surface to take up, in
    plain words; None carries the notice form.
    The caller owns the transaction — the write
    stands or falls with the caller's commit, in
    the write side's standing form."""
    row = db.execute(
        _DELIVERY_WRITE,
        (desk, kind, summary, ask,
         json.dumps(refs, sort_keys=True)),
    ).fetchone()
    return db.execute(
        "SELECT id, desk, kind, summary, ask, refs, delivered_at"
        " FROM deliveries WHERE id = %s",
        (row[0],),
    ).fetchone()
