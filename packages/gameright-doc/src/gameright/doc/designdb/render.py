"""The render leg (GR #2750): the database authors, the docs render.

One direction, in the house's merge/publish generation form: this
module reads the database's standing and writes the repo's files
from it —

- each fact piece's file, serialized from its current sections
  (projected to the fact shape the files carry), and
- ``design/design-snapshot.json``, the machine-readable snapshot: a
  generated repo file carrying every piece, fact, and statement row,
  so a fresh clone and a surface with no direct reach read the
  snapshot and lose nothing.

A render is never hand-edited beside its rows; a hand edit to a
crossed file is drift the next render overwrites. The check form
(``check_renders``) renders in memory and compares against the
standing files by data identity — the rendered file parses to the
same records as the file on disk — which is the form the crossing's
proof and the drift read both travel.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import factsio, store

#: The snapshot's repo path, stated once (the census excludes it by
#: the same name in ``crossing``).
SNAPSHOT_PATH = "design/design-snapshot.json"


def fact_file_text(path: str, triples) -> str:
    """A fact piece's rendered file text from its rows."""
    return factsio.dump_fact_file(path, factsio.join_records(triples))


def snapshot_text(snapshot: dict) -> str:
    """The snapshot document: the database's standing as one
    generated JSON file, in a stable order so its diffs read as the
    rows' changes and nothing else."""
    by_id = {p["id"]: p["path"] for p in snapshot["pieces"]}
    doc = {
        "generated_from": "the design database (the design schema) "
        "by `gameright doc design-render` — a render, never a source",
        "pieces": [
            {k: p[k] for k in ("path", "title", "stratum", "standing")}
            for p in snapshot["pieces"]
        ],
        "facts": [
            {
                "piece": by_id[f["piece_id"]],
                "key": f["key"],
                "record": f["record"],
                "ordinal": f["ordinal"],
            }
            for f in snapshot["facts"]
        ],
        "statements": [
            {
                "id": s["id"],
                "piece": by_id[s["piece_id"]],
                "kind": s["kind"],
                "body": s["body"],
                "standing": s["standing"],
                "source": s["source"],
                "author": s["author"],
                "supersedes_id": s["supersedes_id"],
                "created_at": s["created_at"],
            }
            for s in snapshot["statements"]
        ],
    }
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def _fact_triples(snapshot: dict) -> dict[str, list]:
    by_id = {p["id"]: p["path"] for p in snapshot["pieces"]}
    triples: dict[str, list] = {}
    for fact in snapshot["facts"]:
        triples.setdefault(by_id[fact["piece_id"]], []).append(
            (fact["key"], fact["record"], fact["ordinal"])
        )
    return triples


def render_tree(conn, root: Path) -> dict:
    """Write every render into the tree: the fact pieces' files and
    the snapshot. Returns the counts of what was written."""
    snapshot = store.read_snapshot(conn)
    triples = _fact_triples(snapshot)
    written = 0
    for path, rows in sorted(triples.items()):
        (root / path).write_text(fact_file_text(path, rows), encoding="utf-8")
        written += 1
    (root / SNAPSHOT_PATH).write_text(snapshot_text(snapshot), encoding="utf-8")
    return {"fact_files": written, "snapshot": SNAPSHOT_PATH}


def check_renders(conn, root: Path) -> list[str]:
    """The drift read: every fact piece whose standing file does not
    parse to the records its rows carry, named with its ground. An
    empty return is a clean read — the renders and the files agree
    as data."""
    snapshot = store.read_snapshot(conn)
    triples = _fact_triples(snapshot)
    drift: list[str] = []
    for path, rows in sorted(triples.items()):
        target = root / path
        if not target.exists():
            drift.append(f"{path}: its file does not stand in the tree")
            continue
        standing = factsio.json_normalize(
            factsio.parse_fact_file(path, target.read_text(encoding="utf-8"))
        )
        rendered = factsio.json_normalize(factsio.join_records(rows))
        if standing != rendered:
            drift.append(
                f"{path}: the file's records differ from its rows' records"
            )
    return drift
