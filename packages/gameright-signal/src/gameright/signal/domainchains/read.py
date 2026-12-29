from __future__ import annotations

"""The chain record's read (GR #2575): a chain
composed whole from the store, in the read the
prepared panel carries.

The composition is the read layer's derivation
(``standing_chains``): one row per chain carrying
the whole chain as its document — the frame, the
legs in stated order with their derived states and
their refs' standings, the joints, and the chain's
derived state with its current leg. This module
reads that row and shapes it for a surface; it
derives nothing itself, so the read a surface takes
up and the panel the serve composes cannot disagree
about a chain's state.
"""

_COLUMNS = (
    "id, name, desk, done_condition, source_ref,"
    " authored_at, legs_total, legs_landed, state,"
    " current_leg, legs, joints"
)


def _shape(row) -> dict:
    return {
        "id": int(row[0]),
        "name": row[1],
        "desk": row[2],
        "done_condition": row[3],
        "source_ref": row[4],
        "authored_at": row[5],
        "legs_total": int(row[6]),
        "legs_landed": int(row[7]),
        "state": row[8],
        "current_leg": row[9],
        "legs": row[10],
        "joints": row[11],
    }


def read_chain(db, name: str) -> dict | None:
    """One chain whole from the store, by its stated
    name — or None where no chain of that name
    stands."""
    row = db.execute(
        f"SELECT {_COLUMNS} FROM standing_chains"
        " WHERE name = %s", (name,)).fetchone()
    if row is None:
        return None
    return _shape(row)


def read_summaries(db) -> list:
    """Every standing chain's summary — the frame
    and the derived state, without the legs and
    joints documents — in stated-name order."""
    rows = db.execute(
        "SELECT id, name, desk, done_condition, source_ref,"
        " authored_at, legs_total, legs_landed, state,"
        " current_leg FROM standing_chains"
        " ORDER BY name").fetchall()
    return [{
        "id": int(r[0]), "name": r[1], "desk": r[2],
        "done_condition": r[3], "source_ref": r[4],
        "authored_at": r[5], "legs_total": int(r[6]),
        "legs_landed": int(r[7]), "state": r[8],
        "current_leg": r[9],
    } for r in rows]
