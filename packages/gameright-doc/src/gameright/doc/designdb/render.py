"""The render leg (GR #2750): the database authors, the docs render.

One direction, in the house's merge/publish generation form: this
module reads the database's standing and writes the repo's files
from it —

- each fact piece's file, serialized from its current sections
  (projected to the fact shape the files carry),
- each protocol piece's file (GR #3056): the unit's typed fields
  stated first, in a stated block, then its sections' text — the
  protocol tree generated from the pieces,
- the code-map rows' head file (GR #3065): the head piece's text
  plus the composed table from the codemap family's typed rows,
  so ``design/code-map-rows.md`` stands as the render of the
  piece and the table — where the family does not stand in the
  database (no head text carried, or no rows), the file is not
  this leg's to write and stands as it stands, and
- ``design/design-snapshot.json``, the machine-readable snapshot: a
  generated repo file carrying every piece, fact, and statement row,
  so a fresh clone and a surface with no direct reach read the
  snapshot and lose nothing.

A render is never hand-edited beside its rows; a hand edit to a
crossed file is drift the next render overwrites. The check form
(``check_renders``) renders in memory and compares against the
standing files by data identity — the rendered file parses to the
same records as the file on disk; a protocol file, whose form is
text, is judged by text identity, the prose form of the same
standard — which is the form the crossing's proof and the drift
read both travel.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import codemaprows, factsio, protocolunits, store

#: The snapshot's repo path, stated once (the census excludes it by
#: the same name in ``crossing``).
SNAPSHOT_PATH = "design/design-snapshot.json"

#: The code-map rows' head file, rendered from its piece and the
#: codemap family's rows where the family stands (GR #3065).
CODEMAP_PATH = codemaprows.HEAD_PIECE

#: The generated-file notice a protocol render carries at its
#: head, in the fact render's own form: the rows author the file.
PROTOCOL_NOTICE = (
    "Generated from the design database (the design schema's "
    "protocol pieces) by `gameright doc design-render` — the rows "
    "author this file; do not hand-edit it."
)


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


def _artefact_line(artefact: dict) -> str:
    line = f"- {artefact['name']}"
    if artefact["kind"] == "successor-note":
        if artefact["addressed_to"]:
            line += (
                f" (successor note, addressed to "
                f"{artefact['addressed_to']})"
            )
        else:
            line += " (successor note, no letter)"
    return line


def protocol_file_text(unit: dict) -> str:
    """A protocol piece's rendered file text from its rows: the
    typed fields first, in a stated block, then the sections'
    text in their standing order, the variants' text last under
    its own heads."""
    lines = [
        f"# {unit['name']} — protocol unit {unit['letter']}",
        "",
        f"> {PROTOCOL_NOTICE}",
        "",
        f"Tier: {unit['tier']}",
        f"Mechanical share: {unit['mechanical_share']}",
        f"Level: {unit['level']}",
        f"Owner: {unit['owner']}",
        "",
        "## Artefacts in",
    ]
    incoming = [a for a in unit["artefacts"] if a["direction"] == "in"]
    outgoing = [a for a in unit["artefacts"] if a["direction"] == "out"]
    lines += [_artefact_line(a) for a in incoming] or ["- None named."]
    lines += ["", "## Artefacts out"]
    lines += [_artefact_line(a) for a in outgoing] or ["- None named."]
    lines += ["", "## Tooling gaps"]
    lines += [f"- {gap}" for gap in unit["gaps"]] or ["- None named."]
    lines += ["", "## Tool set"]
    lines += [
        f"- {t['tool']} — {t['form']}" if t["form"] else f"- {t['tool']}"
        for t in unit["tools"]
    ] or ["- None named."]
    if unit["variants"]:
        lines += ["", "## Variants"]
        lines += [
            f"- {v['name']} — {v['purpose']} ({v['standing']})"
            for v in unit["variants"]
        ]
    for slug, head in (
        ("independent", "Independent"),
        ("pairing", "Pairing"),
        ("history", "History"),
        ("residue", "Residue"),
    ):
        text = unit["sections"].get(slug)
        if text:
            lines += ["", f"## {head}", "", text]
    for variant in unit["variants"]:
        text = unit["sections"].get(f"variant/{variant['name']}/text")
        if text:
            lines += ["", f"## Variant: {variant['name']}", "", text]
    return "\n".join(lines) + "\n"


def codemap_file_text(conn) -> str | None:
    """The code-map rows' head file text from the database: the
    head piece's text plus the composed table, or None where
    the codemap family does not stand (GR #3065)."""
    return codemaprows.composed_text(conn)


def render_codemap_file(conn, root: Path) -> bool:
    """Write the one codemap render into the tree, where the
    family stands — the targeted form patch's same-act render
    leg calls, so the tree's rendered rows never stand behind
    the rows. Returns True where the file was written."""
    text = codemap_file_text(conn)
    if text is None:
        return False
    (root / CODEMAP_PATH).write_text(text, encoding="utf-8")
    return True


def render_tree(conn, root: Path) -> dict:
    """Write every render into the tree: the fact pieces' files,
    the protocol pieces' files, the code-map rows' head file
    where its family stands, and the snapshot. Returns the
    counts of what was written."""
    snapshot = store.read_snapshot(conn)
    triples = _fact_triples(snapshot)
    written = 0
    for path, rows in sorted(triples.items()):
        (root / path).write_text(fact_file_text(path, rows), encoding="utf-8")
        written += 1
    protocol_written = 0
    for unit in protocolunits.read_units(conn):
        target = root / unit["piece"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(protocol_file_text(unit), encoding="utf-8")
        protocol_written += 1
    codemap_written = 1 if render_codemap_file(conn, root) else 0
    (root / SNAPSHOT_PATH).write_text(snapshot_text(snapshot), encoding="utf-8")
    return {
        "fact_files": written,
        "protocol_files": protocol_written,
        "codemap_files": codemap_written,
        "snapshot": SNAPSHOT_PATH,
    }


def check_renders(conn, root: Path) -> list[str]:
    """The drift read: every fact piece whose standing file does not
    parse to the records its rows carry, every protocol piece
    whose standing file's text differs from its render, and the
    code-map rows' head file (where its family stands) whose text
    differs from the composed table's render, named with its
    ground. An empty return is a clean read — the renders and
    the files agree as data."""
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
    for unit in protocolunits.read_units(conn):
        target = root / unit["piece"]
        if not target.exists():
            drift.append(f"{unit['piece']}: its file does not stand in the tree")
            continue
        if target.read_text(encoding="utf-8") != protocol_file_text(unit):
            drift.append(
                f"{unit['piece']}: the file's text differs from its "
                "rows' render"
            )
    codemap_text = codemap_file_text(conn)
    if codemap_text is not None:
        target = root / CODEMAP_PATH
        if not target.exists():
            drift.append(
                f"{CODEMAP_PATH}: its file does not stand in the tree"
            )
        elif target.read_text(encoding="utf-8") != codemap_text:
            drift.append(
                f"{CODEMAP_PATH}: the file's text differs from its "
                "rows' render"
            )
    return drift
