"""The private sphere's marks in the layer (GR #2793):
the one home every ingestion path's check reads.

A dispatch marks its session private on its started
record (the `private` standing on the worker record,
stated by the dispatching desk — never inferred from
content). The reported path's writer records the mark
here, in the layer, under every name the record states
— the worker name the dispatch emits under, and the
seat's agent id where the record states it, the two
names the ingestion paths key differently standing as
two rows of one mark — and lands nothing else for it.
From the moment the mark stands, each landing point
reads it here before it lands a worker's standing:

- the write side's worker events (``domainwrite``),
  through :func:`is_marked`, in the write's own
  transaction;
- the Surface Monitor's domain sink, on the connection
  it already holds, by the movement's worker name —
  the filesystem leg's movements and the runtime leg's
  closures alike, since both land through the sink;
- the read layer's composed standings, which exclude
  a name whose mark stands at or before its earliest
  evidence (the views carry that form themselves).

A row here carries no content of the session: a name,
a moment, the desk that stated it — the minimum the
checks read. The mark is never retroactive: it governs
what enters from the marked dispatch forward, and a
name whose evidence in the layer predates its mark is
pre-mark history the mark does not reach. There is no
unmark act: a dispatch that should not have been
private is a new dispatch, not a retraction.
"""

from __future__ import annotations

__all__ = ["is_marked", "marked_at", "record_mark"]

_MARKED_AT_SQL = """
SELECT EXTRACT(EPOCH FROM marked_at) FROM private_marks
WHERE name = %s
"""

_RECORD_SQL = """
INSERT INTO private_marks (name, marked_at, desk)
VALUES (%s, to_timestamp(%s), %s)
ON CONFLICT (name) DO NOTHING
"""


def marked_at(db, name: str) -> float | None:
    """The moment the mark on ``name`` stands from, as
    epoch seconds — or None where no mark stands. The
    read layer's scoping reads this form: a mark at or
    before a name's earliest evidence governs that
    evidence's standing; a later mark does not reach
    back over it."""
    row = db.execute(_MARKED_AT_SQL, (name,)).fetchone()
    return float(row[0]) if row is not None else None


def is_marked(db, name: str) -> bool:
    """Whether a private mark stands on ``name`` — the
    landing points' check, read in the landing's own
    transaction so the mark and the landing it refuses
    never stand in a torn order."""
    return marked_at(db, name) is not None


def record_mark(db, names, at: float, desk: str) -> list[str]:
    """Record one dispatch's mark under every name it
    states, at the dispatch's own moment: each name not
    already marked takes its row, in the caller's
    transaction. Returns the names the mark newly
    stands on — a name already marked keeps its first
    mark's moment and desk, the dispatch's own act
    being the mark's only writer."""
    landed = []
    for name in names:
        name = str(name or "")
        if not name:
            continue
        cursor = db.execute(_RECORD_SQL, (name, float(at), str(desk or "")))
        if cursor.rowcount > 0:
            landed.append(name)
    return landed
