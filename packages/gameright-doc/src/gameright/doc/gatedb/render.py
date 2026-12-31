"""The gates registry's render (GR #2978): gates.md reassembled
from the coordination tables — one direction, as with the design
render: the database authors, the document renders. The render
reproduces the file's standing form exactly (the crossing's
acceptance is byte-equality with the file it crossed from, diff
shown), so a reader of the file and a reader of the tables see
the one registry."""
from __future__ import annotations

from pathlib import Path

from . import schema


def _block_line(block: dict) -> str:
    if "raw" in block:
        return block["raw"]
    return f"- **{block['lead']}** {block['text']}"


def render_text(conn) -> str:
    """The whole registry file, from rows."""
    with conn.cursor() as cur:
        cur.execute(f"SELECT key, text FROM {schema.SCHEMA}.gates_meta")
        meta = dict(cur.fetchall())
        cur.execute(
            f"SELECT label, title, blocks, standing_position, removed_position, "
            f"removed_blocks FROM {schema.SCHEMA}.gates "
            "ORDER BY COALESCE(standing_position, removed_position)"
        )
        rows = cur.fetchall()
    standing = sorted(
        (r for r in rows if r[3] is not None), key=lambda r: r[3]
    )
    removed = sorted(
        (r for r in rows if r[4] is not None), key=lambda r: r[4]
    )
    chunks: list[str] = []
    for label, title, blocks, _sp, _rp, _rb in standing:
        chunk = f"## {label} · {title}"
        if blocks:
            chunk += "\n" + "\n".join(_block_line(b) for b in blocks)
        chunks.append(chunk)
    removed_chunks: list[str] = []
    for _label, _title, _blocks, _sp, _rp, removed_blocks in removed:
        removed_chunks.append(
            "\n".join(_block_line(b) for b in (removed_blocks or []))
        )
    text = meta["header"] + "\n\n" + "\n\n".join(chunks)
    text += "\n\n" + meta["removed_heading"] + "\n\n" + "\n\n".join(removed_chunks)
    return text + "\n"


def check_render(conn, root: Path) -> list[str]:
    """Drift lines: the standing file against its rows ([] = agree)."""
    target = root / "gates.md"
    if not target.is_file():
        return [f"{target}: no standing file to check the render against."]
    standing = target.read_text(encoding="utf-8")
    rendered = render_text(conn)
    if standing == rendered:
        return []
    return [
        f"{target}: the standing file differs from the registry's render "
        f"({len(standing)} bytes standing, {len(rendered)} rendered) — "
        "the tables are the registry; re-render, or cross the file's "
        "edits into the tables first."
    ]
