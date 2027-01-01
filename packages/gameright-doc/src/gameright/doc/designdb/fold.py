"""The fold (GR #3032): a standing statement folded into the
corpus, by the Document worker's route.

A statement row is a settlement dispatched before its piece's
prose carries it (the schema's own statement of the two strata's
relation). The fold is the act that carries it in: one section
row on the statement's piece, appended — sections are
append-only, and the current set is the ``current_sections``
derivation — established by the statement it folds
(``statement_id``), so the section standing on the piece IS the
statement's record that its fold landed, readable at the asking
by the join. No statement row is edited by its fold, no second
channel stands for it: the section write fires the standing
sections notice with the same key (GR #3011's discipline — the
notice on the write is the completion notice).

The folded text is the statement's body carried whole, headed by
its provenance — a closed set (the SQL Design desk's verdict on
this route, GR #3032): the statement's source, its author, and
its verbatim origin where the statement is a relayed ruling,
each stated only where it stands, and nothing beyond. The fold
carries; it does not annotate. Where a statement's own row is
silent on its source, the folding act may supply the provenance
it read at the statement's origin (its commissioning card's
face); the supplied value enters the fold's head, never the
statement's row — a statement row is a record, and the fold does
not rewrite its origin.

The route refuses in plain words, and writes nothing, where:
the statement does not stand; the statement does not stand
``standing`` in the statement_standings derivation; or the
statement already carries its fold — a current section
established by it stands. The route is idempotent by reading:
a second fold of the same statement is the third refusal,
never a duplicate section.

The unfolded set is a read in this module's own form
(:func:`unfolded_statements`): standing statements on prose
pieces at or above a stated floor, carrying no fold. The floor
is the worker's stated seating bound — the first statement of
the population the fold's absence was named on (GR #3032's
census: statement 103, the first dispatched after the
design-notice build landed, statement 102 recording that
landing). Statements below the floor stand carried by their
era's forms — the crossing's rows for fact pieces, their
pieces' prose for the file era's folds — and are not this
route's set; fact pieces' statements travel the fact route,
never this one.
"""
from __future__ import annotations

from . import schema
from .store import DesignDbError


def fold_slug(statement_id: int) -> str:
    """A fold's slug on its piece: the statement's own name —
    additive by construction, never restating another slug."""
    return f"statement-{statement_id}"


def provenance_head(
    *,
    source: str = "",
    author: str = "",
    verbatim_origin: str = "",
) -> str:
    """The fold's provenance head: the closed set — source,
    author, verbatim origin — each line stated only where its
    value stands, in that order, and nothing beyond."""
    lines = []
    if source:
        lines.append(f"Source: {source}")
    if author:
        lines.append(f"Author: {author}")
    if verbatim_origin:
        lines.append(f"Verbatim origin: {verbatim_origin}")
    return "\n".join(lines)


def folded_body(
    statement: dict,
    *,
    source: str | None = None,
    verbatim_origin: str = "",
) -> str:
    """A statement's folded text: its provenance head where any
    of the closed set stands, then its body carried whole."""
    head = provenance_head(
        source=statement["source"] if source is None else source,
        author=statement["author"],
        verbatim_origin=verbatim_origin,
    )
    if not head:
        return statement["body"]
    return f"{head}\n\n{statement['body']}"


def read_statement(conn, statement_id: int) -> dict | None:
    """One statement with its piece and its derived standing,
    or None where it does not stand."""
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT s.id, p.path, p.stratum, s.kind, s.body,
                       d.standing, s.source, s.author
                FROM {schema.SCHEMA}.statements s
                JOIN {schema.SCHEMA}.pieces p ON p.id = s.piece_id
                JOIN {schema.SCHEMA}.statement_standings d
                    ON d.id = s.id
                WHERE s.id = %s""",
            (statement_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "piece": row[1],
        "stratum": row[2],
        "kind": row[3],
        "body": row[4],
        "standing": row[5],
        "source": row[6],
        "author": row[7],
    }


def fold_section_id(conn, statement_id: int) -> int | None:
    """The current section a statement's fold stands as, or
    None where the statement carries no fold."""
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT id FROM {schema.SCHEMA}.current_sections
                WHERE statement_id = %s""",
            (statement_id,),
        )
        row = cur.fetchone()
    return row[0] if row is not None else None


def fold_statement(
    conn,
    statement_id: int,
    *,
    source: str | None = None,
    verbatim_origin: str = "",
) -> dict:
    """Fold one standing statement into the corpus: one section
    row appended on its piece, established by it, in the
    caller's transaction.

    ``source`` and ``verbatim_origin`` supply provenance the
    statement's own row does not carry (read at the statement's
    origin by the folding act); they enter the fold's head only.
    Returns the fold's identity: ``{"section", "statement",
    "piece", "slug"}``.
    """
    statement = read_statement(conn, statement_id)
    if statement is None:
        raise DesignDbError(
            f"Statement {statement_id} does not stand in the "
            "design database. Nothing was written."
        )
    if statement["standing"] != "standing":
        raise DesignDbError(
            f"Statement {statement_id} stands "
            f"{statement['standing']}, not standing: the fold "
            "carries standing statements only. Nothing was "
            "written."
        )
    standing_section = fold_section_id(conn, statement_id)
    if standing_section is not None:
        raise DesignDbError(
            f"Statement {statement_id} already carries its "
            f"fold (section {standing_section} on "
            f"{statement['piece']}). Nothing was written."
        )
    body = folded_body(
        statement, source=source, verbatim_origin=verbatim_origin
    )
    slug = fold_slug(statement_id)
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT piece_id FROM {schema.SCHEMA}.statements
                WHERE id = %s""",
            (statement_id,),
        )
        piece_id = cur.fetchone()[0]
        cur.execute(
            f"""SELECT COALESCE(MAX(ordinal), -1) + 1
                FROM {schema.SCHEMA}.sections WHERE piece_id = %s""",
            (piece_id,),
        )
        ordinal = cur.fetchone()[0]
        cur.execute(
            f"""INSERT INTO {schema.SCHEMA}.sections
                (piece_id, slug, ordinal, body, document, statement_id)
                VALUES (%s, %s, %s, %s, NULL, %s) RETURNING id""",
            (piece_id, slug, ordinal, body, statement_id),
        )
        section_id = cur.fetchone()[0]
    return {
        "section": section_id,
        "statement": statement_id,
        "piece": statement["piece"],
        "slug": slug,
    }


def unfolded_statements(conn, *, floor_id: int) -> list[dict]:
    """The unfolded set, read whole: standing statements on
    prose pieces at or above ``floor_id``, carrying no fold —
    a current section established by the statement — in the
    statements' own order. Each entry carries the fields the
    fold's provenance head reads."""
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT s.id, p.path, s.kind, s.source, s.author
                FROM {schema.SCHEMA}.statements s
                JOIN {schema.SCHEMA}.pieces p ON p.id = s.piece_id
                JOIN {schema.SCHEMA}.statement_standings d
                    ON d.id = s.id
                WHERE d.standing = 'standing'
                    AND p.stratum = 'prose'
                    AND s.id >= %s
                    AND NOT EXISTS (
                        SELECT 1 FROM {schema.SCHEMA}.current_sections cs
                        WHERE cs.statement_id = s.id)
                ORDER BY s.id""",
            (floor_id,),
        )
        return [
            {
                "id": r[0],
                "piece": r[1],
                "kind": r[2],
                "source": r[3],
                "author": r[4],
            }
            for r in cur.fetchall()
        ]


def fold_unfolded(
    conn,
    *,
    floor_id: int,
    provenance: dict | None = None,
) -> list[dict]:
    """Fold the unfolded set whole, in the statements' order:
    each fold in the caller's transaction as its own act —
    the caller commits per fold or whole, as its form states.
    ``provenance`` maps a statement id to the provenance the
    folding act supplies for it (``source`` /
    ``verbatim_origin``), read at the statement's origin.
    Returns the folds, in the order they landed."""
    provenance = provenance or {}
    folds = []
    for statement in unfolded_statements(conn, floor_id=floor_id):
        supplied = provenance.get(statement["id"], {})
        folds.append(
            fold_statement(
                conn,
                statement["id"],
                source=supplied.get("source"),
                verbatim_origin=supplied.get("verbatim_origin", ""),
            )
        )
    return folds
