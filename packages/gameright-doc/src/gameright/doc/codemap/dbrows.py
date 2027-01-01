"""The code-map rows' database form (GR #3065): the typed
rows in the design database, read and written where a
database stands — the consumption rule GR #3064 settled,
applied to the rows: where a database stands (the design DSN
resolves, the database answers, the codemap family stands
populated) AND the tree is the instance's tree, the family's
row, sweep, patch and sync acts stand on the tables; where
none stands, the file forms answer whole, as they always
have — the table stands in GameRight's design instance only
(statement 133), and trees without an instance keep the file
forms entire.

The tree's identity is read in the record's own terms: the
database's head text — the head piece's standing section — is
this tree's head text (the head file whole where fragments
stand beside it; the head portion of the rendered rows file
where they do not). A checkout whose head differs is another
state of the corpus, and the file form answers for it: its
rows are its own committed form.

The design database's layer is reached lazily, inside the
acts: this package's family never stands on the database
being importable, only on it answering.
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found.codemaprows import (
    ROWS_REL,
    codemap_fragments_stand,
)

from .format import parse_rows


def head_portion(text: str) -> str:
    """A rows file's head portion: every line through the
    table's separator line — the prose, the header, the
    separator — byte as it stands. Where no header stands,
    the whole text is the portion (no table follows it)."""
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        cells = [
            cell.strip()
            for cell in line.strip().strip("|").split("|")
        ]
        if (
            len(cells) >= 2
            and cells[0].lower() == "system"
            and "live" in cells[1].lower()
        ):
            return "".join(lines[: index + 2])
    return text


def tree_head_text(root: Path) -> str | None:
    """The tree's head text in the database's terms, or None
    where the rows file does not stand: the head file whole
    where fragments stand beside it (the pre-crossing form),
    its head portion where the file stands as the render."""
    path = root / ROWS_REL
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None
    if codemap_fragments_stand(root):
        return text
    return head_portion(text)


class DatabaseRows:
    """One standing database form for a tree: the connection,
    the composed text, and its rows. The caller closes it."""

    def __init__(self, conn, text: str):
        self.conn = conn
        self.text = text
        self.rows = parse_rows(text)

    def close(self) -> None:
        self.conn.close()


def open_rows(root: Path) -> DatabaseRows | None:
    """The database form standing for this tree, or None: the
    design DSN resolves, the database answers, the codemap
    family stands populated, and the database's head text is
    this tree's head text. Every leg's failure is the file
    form's to answer — None, never a refusal: the database
    form is one source of the same record, and its absence is
    a standing state, not a defect."""
    head = tree_head_text(root)
    if head is None:
        return None
    try:
        from gameright.doc.designdb import codemaprows, store
    except ImportError:
        return None
    try:
        dsn = store.resolve_dsn()
    except store.DesignDbError:
        return None
    try:
        conn = store.connect(dsn)
    except Exception:
        return None
    try:
        family = codemaprows.read_codemap(conn)
        text = codemaprows.composed_text(conn)
    except Exception:
        conn.close()
        return None
    if text is None or family["head"] != head:
        conn.close()
        return None
    return DatabaseRows(conn, text)


def load_rows(root: Path) -> tuple[list, str] | None:
    """(rows, composed text) from the database form, or None
    where it does not stand for this tree — the read the
    family's row and sweep acts and sync's render stand on,
    in the file loader's own return form."""
    session = open_rows(root)
    if session is None:
        return None
    try:
        return session.rows, session.text
    finally:
        session.close()


def write_row(root: Path, session: DatabaseRows, system: str,
              live: str) -> dict:
    """State one row through the standing write route, in the
    act: the superseding row appended by the design
    database's own write, the tree's rendered rows file
    following in the same act (the design-fact route's
    discipline — the render never stands behind the rows),
    the transaction committed whole or rolled back whole.
    Returns the stated row, read back from the tables."""
    from gameright.doc.designdb import codemaprows, render

    try:
        row = codemaprows.write_row(session.conn, system, live)
        render.render_codemap_file(session.conn, root)
        session.conn.commit()
    except Exception:
        session.conn.rollback()
        raise
    return row


def retire_row(root: Path, session: DatabaseRows, system: str) -> dict:
    """Retire one system through the standing write route: the
    superseding row carrying the terminal standing, the
    render following in the same act, committed whole or not
    at all. Returns the retired row, read back."""
    from gameright.doc.designdb import codemaprows, render

    try:
        row = codemaprows.retire_row(session.conn, system)
        render.render_codemap_file(session.conn, root)
        session.conn.commit()
    except Exception:
        session.conn.rollback()
        raise
    return row
