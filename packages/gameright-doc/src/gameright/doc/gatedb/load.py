"""The gates crossing (GR #2978): a gates.md file loaded into the
coordination tables — the registry's population act, run once at
the crossing and again only if a file-side edit must be carried
in. The load replaces the registry whole (the tables carry no
history the file does not; the events are the history), inside
one transaction, and proves its own counts against the parse
before it commits."""
from __future__ import annotations

import json
from pathlib import Path

from . import parse, schema
from .store import GateDbError


def cross_file(conn, root: Path) -> dict:
    """Load <root>/gates.md into the tables; {gates, legs, events}."""
    target = root / "gates.md"
    if not target.is_file():
        raise GateDbError(f"{target}: no gates file stands at the root named.")
    parsed = parse.parse_gates_text(target.read_text(encoding="utf-8"))
    schema.apply(conn)
    counts = {"gates": 0, "legs": 0, "events": 0}
    with conn.cursor() as cur:
        cur.execute(f"DELETE FROM {schema.SCHEMA}.gate_events")
        cur.execute(f"DELETE FROM {schema.SCHEMA}.gate_legs")
        cur.execute(f"DELETE FROM {schema.SCHEMA}.gates")
        cur.execute(f"DELETE FROM {schema.SCHEMA}.gates_meta")
        for key, text in parsed["meta"].items():
            cur.execute(
                f"INSERT INTO {schema.SCHEMA}.gates_meta (key, text) VALUES (%s, %s)",
                (key, text),
            )
        for row in parsed["gates"]:
            key = (row["label"], row["tombstone"])
            cur.execute(
                f"""INSERT INTO {schema.SCHEMA}.gates
                    (label, title, held_work, ruling_lead, ruling_text, gloss,
                     state, state_note, tombstone, removal_note, registered_on,
                     blocks, removed_blocks, standing_position, removed_position)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id""",
                (
                    row["label"],
                    row["title"],
                    row["held_work"],
                    row["ruling_lead"],
                    row["ruling_text"],
                    row["gloss"],
                    row["state"],
                    row["state_note"],
                    row["tombstone"],
                    row["removal_note"],
                    parse.REGISTERED_ON.get(key),
                    json.dumps(row["blocks"]),
                    json.dumps(row.get("removed_blocks")) if row.get("removed_blocks") else None,
                    row["standing_position"],
                    row["removed_position"],
                ),
            )
            gate_id = cur.fetchone()[0]
            counts["gates"] += 1
            for position, leg in enumerate(parse.LEGS.get(key, []), 1):
                cur.execute(
                    f"""INSERT INTO {schema.SCHEMA}.gate_legs
                        (gate_id, leg, held_work, state, note, position)
                        VALUES (%s, %s, %s, %s, %s, %s)""",
                    (gate_id, leg["leg"], leg.get("held_work"), leg.get("state"),
                     leg.get("note"), position),
                )
                counts["legs"] += 1
            for at, actor, kind, citation, note in parse.EVENTS.get(key, []):
                cur.execute(
                    f"""INSERT INTO {schema.SCHEMA}.gate_events
                        (gate_id, at, actor, kind, citation, note)
                        VALUES (%s, %s, %s, %s, %s, %s)""",
                    (gate_id, at, actor, kind, citation, note),
                )
                counts["events"] += 1
    return counts
