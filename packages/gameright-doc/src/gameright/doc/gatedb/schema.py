"""The approval gates registry's schema (GR #2978; rebuild Step 4):
the registry the Author's approval gates stand in, as tables on the
shared PostgreSQL server, in a schema of its own — ``coordination``
— because the registry is house coordination state, not design data
and not signal data (the SQL Design desk's verdict, 2026-12-31).

The modelling follows the file it crosses from
(``~/workspace/coordination/gates.md``), read whole:

- ``gates`` — one row per gate, standing or removed. Identity is
  the surrogate id: the file itself proves the label cannot be the
  key — the number G-9 was removed on 2026-12-14 (the theoviralogy
  republication) and later reused by the actuator gate. The row
  carries the decomposed face (label, title, held_work, the ruling
  lead and text, the house gloss as its own column — the file marks
  gloss against verbatim and the model keeps the distinction as
  data — state, state_note) beside ``blocks``: the entry's authored
  blocks whole, in order, the fidelity face the render reassembles
  (the house's standing pattern: columns the query face, the whole
  record the fidelity face). State stands under a CHECK over the
  file's own vocabulary, including G-5's lead phrase as the file
  writes it. A removed gate is a tombstone row: its removal stands
  in ``removal_note``, and its place in each of the file's two
  lists in ``standing_position`` / ``removed_position`` (G-1 stands
  in both: a stub heading among the standing entries, its record
  under Removed gates).
- ``gate_legs`` — a gate's component legs as their own table
  (the desk's ruling over child gates: legs carry no label, no
  tombstone, no registry identity of their own). G-2's two required
  sub-gates and G-9's actuator legs are the standing population.
- ``gate_events`` — the file's dated history as events: actor,
  citation (her words verbatim or the board ref, as the file
  carries it), and kind under a CHECK over the named vocabulary
  (the desk's tightening: registered, state-changed, released,
  partially-released, corrected, removed, note — extended by
  migration when a new kind is earned, never by a free string).
- ``gates_meta`` — the document's standing parts that are no
  gate's: the header prose and the Removed gates heading, carried
  as data so the render reassembles the whole file from rows.
"""
from __future__ import annotations

#: The schema this package owns. Every statement below is qualified
#: with it; no statement here names another schema's table.
SCHEMA = "coordination"

#: The gate states the file's own vocabulary carries.
STATES: tuple[str, ...] = (
    "WAITING",
    "RELEASED",
    "PARKED",
    "CLOSED",
    "PARTIALLY RELEASED",
    "TRACKING ISSUE CLOSED BY THE AUTHOR",
)

#: The gate event kinds (the desk's named vocabulary).
EVENT_KINDS: tuple[str, ...] = (
    "registered",
    "state-changed",
    "released",
    "partially-released",
    "corrected",
    "removed",
    "note",
)

_STATES_SQL = ", ".join(f"'{state}'" for state in STATES)
_KINDS_SQL = ", ".join(f"'{kind}'" for kind in EVENT_KINDS)

SPECS: tuple[str, ...] = (
    f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.gates (
        id BIGSERIAL PRIMARY KEY,
        label TEXT NOT NULL,
        title TEXT NOT NULL,
        held_work TEXT,
        ruling_lead TEXT,
        ruling_text TEXT,
        gloss TEXT,
        state TEXT CHECK (state IN ({_STATES_SQL})),
        state_note TEXT,
        tombstone BOOLEAN NOT NULL DEFAULT FALSE,
        removal_note TEXT,
        registered_on DATE,
        blocks JSON NOT NULL,
        removed_blocks JSON,
        standing_position INTEGER,
        removed_position INTEGER,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.gate_legs (
        id BIGSERIAL PRIMARY KEY,
        gate_id BIGINT NOT NULL REFERENCES {SCHEMA}.gates(id),
        leg TEXT NOT NULL,
        held_work TEXT,
        state TEXT,
        note TEXT,
        position INTEGER NOT NULL,
        UNIQUE (gate_id, leg)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.gate_events (
        id BIGSERIAL PRIMARY KEY,
        gate_id BIGINT NOT NULL REFERENCES {SCHEMA}.gates(id),
        at DATE NOT NULL,
        actor TEXT NOT NULL,
        kind TEXT NOT NULL CHECK (kind IN ({_KINDS_SQL})),
        citation TEXT,
        note TEXT
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.gates_meta (
        key TEXT PRIMARY KEY,
        text TEXT NOT NULL
    )""",
)


def apply(conn) -> None:
    """Stand the schema's tables up (idempotent)."""
    with conn.cursor() as cur:
        for spec in SPECS:
            cur.execute(spec)
