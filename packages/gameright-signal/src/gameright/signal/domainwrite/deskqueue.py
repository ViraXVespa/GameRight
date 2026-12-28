from __future__ import annotations

"""**A desk's pull-queue: the standing write, the
take, the finish, the hold** (GR #2304; the hold
GR #2326; the by-id finish GR #2331). A desk's triaged
feed stands in the layer as ``desk_queue`` rows —
one per item, in the triaged order — for the desk
to take in order, where before it the feed stood
as card text on GR #2249 and work reached the desk
as pushes: deliveries consumed into an egress
inbox in the layer's sense only, nothing
downstream of the inbox actuating the surface, so
a consumed push left the surface idle with the
feed unworked. The queue is the standing source
of work; idle-on-empty is correct only when the
queue itself reads empty.

The desk is addressed by identity in the
deliveries' text form — any identity, enrolled or
listener-watched — and no worker row is derived
anywhere on this path (GR #2267's hole stands on
its own ground, unforked). The acts stand in the
write side's form: the row read back as the act's
evidence, the caller owning the transaction.
"""

import json


_ROW = (
    "SELECT id, desk, position, item, refs, state,"
    " queued_at, taken_at, finished_at, outcome"
    " FROM desk_queue"
)


def stand_item(db, desk: str, item: str, refs, *,
               held: bool = False,
               position: int | None = None):
    """Stand one item in a desk's queue and read the
    row back as the act's evidence. Without a named
    position the item stands at the queue's tail —
    the triage act's ordinary form, items stood in
    the order they are charged; a named position
    stands the item there, and the queue's unique
    (desk, position) refuses a collision whole. A
    held item stands visible and untakeable until
    :func:`release_item` stands it queued — the
    form for feed items named before their staging
    lands."""
    if position is None:
        tail = db.execute(
            "SELECT COALESCE(MAX(position), 0) + 1"
            " FROM desk_queue WHERE desk = %s",
            (desk,),
        ).fetchone()
        position = int(tail[0])
    row = db.execute(
        "INSERT INTO desk_queue"
        " (desk, position, item, refs, state)"
        " VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (desk, position, item,
         json.dumps(refs, sort_keys=True),
         "held" if held else "queued"),
    ).fetchone()
    return db.execute(
        _ROW + " WHERE id = %s", (row[0],)).fetchone()


def release_item(db, desk: str, item_id: int):
    """Stand a held item queued — the release act,
    when the staging the feed waited on lands. The
    row read back as the act's evidence; a row not
    standing held refuses by returning None, and a
    row of another desk's queue is not this act's
    to release."""
    row = db.execute(
        "UPDATE desk_queue SET state = 'queued'"
        " WHERE id = %s AND desk = %s AND state = 'held'"
        " RETURNING id",
        (item_id, desk),
    ).fetchone()
    if row is None:
        return None
    return db.execute(
        _ROW + " WHERE id = %s", (row[0],)).fetchone()


def hold_item(db, desk: str, item_id: int):
    """Stand a standing item held — the hold act
    (GR #2326): a queued or taken row moves to
    held, its position, item, and refs preserved
    whole, untakeable until :func:`release_item`
    stands it queued again. A paused item holds
    its place without holding the queue: the take
    reads queued rows only, so a held head is
    passed by, not stood behind. Holding a taken
    item un-takes it — the table's lifecycle form
    carries no taken stamp on a held row, and the
    stamp was the take's: the take is what the
    hold undoes, its session's standing the desk's
    own record to carry. The row read back as the
    act's evidence; a row not standing queued or
    taken — held already, finished, another desk's,
    or absent — refuses by returning None."""
    row = db.execute(
        "UPDATE desk_queue"
        " SET state = 'held', taken_at = NULL"
        " WHERE id = %s AND desk = %s"
        " AND state IN ('queued', 'taken')"
        " RETURNING id",
        (item_id, desk),
    ).fetchone()
    if row is None:
        return None
    return db.execute(
        _ROW + " WHERE id = %s", (row[0],)).fetchone()


def take_next(db, desk: str):
    """Take the desk's head queued item, in the
    caller's transaction: the lowest-position queued
    row stands taken, its stamp written in the act,
    and the row is read back as the evidence. A row
    already standing taken is the desk's current
    work and re-reads as itself — the take is
    idempotent, in the dispatch take's form, so a
    desk re-asking after any interruption resumes
    the item it holds rather than advancing past it.
    No queued row standing: None — the queue reads
    empty for this desk, and idle is correct only
    then."""
    standing = db.execute(
        _ROW + " WHERE desk = %s AND state = 'taken'"
        " ORDER BY position LIMIT 1",
        (desk,),
    ).fetchone()
    if standing is not None:
        return standing
    row = db.execute(
        "UPDATE desk_queue"
        " SET state = 'taken',"
        " taken_at = clock_timestamp()"
        " WHERE id = ("
        " SELECT id FROM desk_queue"
        " WHERE desk = %s AND state = 'queued'"
        " ORDER BY position LIMIT 1)"
        " RETURNING id",
        (desk,),
    ).fetchone()
    if row is None:
        return None
    return db.execute(
        _ROW + " WHERE id = %s", (row[0],)).fetchone()


def finish_taken(db, desk: str, outcome: str):
    """Finish the desk's taken item with its
    outcome, in the caller's transaction, and read
    the queue's advance back in the same act: the
    finished row, and the item now standing at the
    queue's head (the lowest-position queued row),
    or None where the queue stands drained past it.
    The finish is the desk's own report through the
    layer — the item closes on its outcome's word,
    never on silence. No taken row standing: the
    pair (None, head) — the refusal is the caller's
    to name."""
    row = db.execute(
        "UPDATE desk_queue"
        " SET state = 'finished',"
        " finished_at = clock_timestamp(), outcome = %s"
        " WHERE id = ("
        " SELECT id FROM desk_queue"
        " WHERE desk = %s AND state = 'taken'"
        " ORDER BY position LIMIT 1)"
        " RETURNING id",
        (outcome, desk),
    ).fetchone()
    head = db.execute(
        _ROW + " WHERE desk = %s AND state = 'queued'"
        " ORDER BY position LIMIT 1",
        (desk,),
    ).fetchone()
    if row is None:
        return None, head
    finished = db.execute(
        _ROW + " WHERE id = %s", (row[0],)).fetchone()
    return finished, head


def finish_item(db, desk: str, item_id: int, outcome: str):
    """Finish one standing row by its id, with its
    outcome, in the caller's transaction, and read
    the queue's advance back in the same act as
    :func:`finish_taken`'s pair: the finished row,
    and the item now standing at the queue's head.
    The by-id form carries two callers. A session's
    finish names its own item — the feeding
    driver's printed finish act carries the item's
    id, and the id is the act's address, not a
    decoration: the named row is the row that
    closes. And a desk closing a standing item
    whose charge was re-formed elsewhere — the
    supersede close (GR #2331): the re-formed item
    stands first, then the superseded row closes
    by id on an outcome naming the re-stand, so
    the charge never stands absent from the queue
    and no ghost row stands beside its re-form.
    The table's lifecycle pairs stand or fall
    together — a finished row carries its take —
    so the close of a row that never stood taken
    passes through the desk's own take in the
    same act: the desk takes the item into its
    hand and closes it on the outcome, the take
    and the finish stamping the one moment, as
    the operator closes of GR #2304's first
    remainders already read. A row standing
    queued, held, or taken closes; a finished
    row, another desk's row, or an absent id
    refuses by returning the pair (None, head)."""
    row = db.execute(
        "UPDATE desk_queue"
        " SET state = 'finished',"
        " taken_at = COALESCE(taken_at,"
        " clock_timestamp()),"
        " finished_at = clock_timestamp(), outcome = %s"
        " WHERE id = %s AND desk = %s"
        " AND state IN ('queued', 'held', 'taken')"
        " RETURNING id",
        (outcome, item_id, desk),
    ).fetchone()
    head = db.execute(
        _ROW + " WHERE desk = %s AND state = 'queued'"
        " ORDER BY position LIMIT 1",
        (desk,),
    ).fetchone()
    if row is None:
        return None, head
    finished = db.execute(
        _ROW + " WHERE id = %s", (row[0],)).fetchone()
    return finished, head


def standings(db, desk: str | None = None):
    """The queue as it stands — every row for the
    named desk in position order, or every desk's
    rows (desk, then position) where none is named.
    The read the list act prints and the feeding
    driver derives from."""
    if desk is None:
        return db.execute(
            _ROW + " ORDER BY desk, position").fetchall()
    return db.execute(
        _ROW + " WHERE desk = %s ORDER BY position",
        (desk,)).fetchall()
