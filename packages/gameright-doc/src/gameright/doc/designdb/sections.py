"""Sections: the design record's model, and the crossing that
stands it up from the stopgap facts table (GR #2972; design §12.6).

A section is one row of a piece's record: its slug, its ordinal,
and its value in one of two forms — a scalar stands in the body as
its JSON text (so a string and a number never collide in one
column's reading), and a genuinely structured value — a mapping
or a list — stands in the document column, as JSON on the standing
key-order ground (``schema``). Exactly one form stands on a row;
the table's CHECK states it.

Sections are append-only. A restatement is a newer row under the
same slug; the current set is the ``current_sections`` derivation.
The one act that replaces a piece's sections whole is the file
crossing (``crossing.cross_tree``), whose semantics have been
replace-whole since GR #2750: a re-cross reads the file as it
stands, and its rows are the file's, stated in one transaction.

``cross_facts`` is this step's migration act, run once by the
landing and never by ``schema.apply``: it decomposes every
standing fact row into a section (the establishing statement is
NULL — the crossing's provenance is the step's landing record, not
a population of invented statements), proves the projection equal
to the standing facts as data before it returns, and leaves the
old table standing for the landing's final act, ``drop_facts``,
which runs only after the repointed routes have rendered from the
new schema byte-identical.
"""
from __future__ import annotations

import json

from . import factsio, schema


class SectionsError(Exception):
    """A refusal in plain words: the caller prints it as it stands."""


def value_to_row(value) -> tuple[str | None, str | None]:
    """A record's value as a section row's (body, document): a
    mapping or a list stands in the document, as its canonical JSON
    text; a scalar stands in the body, as its JSON text."""
    value = factsio.json_normalize(value)
    if isinstance(value, (dict, list)):
        return None, json.dumps(value, ensure_ascii=False)
    return json.dumps(value, ensure_ascii=False), None


def row_to_value(body: str | None, document_text: str | None):
    """A section row's value, back in its JSON-carried form: the
    document parsed, or the body's JSON text parsed."""
    if document_text is not None:
        return json.loads(document_text)
    return json.loads(body)


def current_triples(conn) -> list[tuple[int, str, object, int]]:
    """The current section set as fact-shaped triples —
    (piece_id, key, record, ordinal) — the projection the render
    and the snapshot carry, in standing order.

    The projection is the fact stratum's: it reads fact pieces
    only. A prose piece's sections carry text, not records — the
    fold's sections are the standing case (GR #3032) — and a
    fact-shaped read over them is a category error the projection
    made until GR #3056's course, when the fold's standing
    population first stood beside it: the snapshot read died on
    prose text it was never shaped to parse. Prose sections are
    read as text, by :func:`current_texts`."""
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT cs.piece_id, cs.slug, cs.body,
                    cs.document::text, cs.ordinal
                FROM {schema.SCHEMA}.current_sections cs
                JOIN {schema.SCHEMA}.pieces p ON p.id = cs.piece_id
                WHERE p.stratum = 'fact'
                ORDER BY cs.piece_id, cs.ordinal"""
        )
        return [
            (r[0], r[1], row_to_value(r[2], r[3]), r[4])
            for r in cur.fetchall()
        ]


def current_texts(conn) -> list[tuple[int, str, str, int]]:
    """The current prose sections as text — (piece_id, slug, body,
    ordinal) — the prose stratum's read, beside the fact
    projection: a prose piece's sections carry their text in the
    body, and the current set is the same derivation read in its
    own form."""
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT cs.piece_id, cs.slug, cs.body, cs.ordinal
                FROM {schema.SCHEMA}.current_sections cs
                JOIN {schema.SCHEMA}.pieces p ON p.id = cs.piece_id
                WHERE p.stratum = 'prose' AND cs.body IS NOT NULL
                ORDER BY cs.piece_id, cs.ordinal"""
        )
        return [(r[0], r[1], r[2], r[3]) for r in cur.fetchall()]


def cross_facts(conn) -> dict:
    """Decompose the standing facts into sections, in the caller's
    transaction. Refuses where the crossing already stands (a
    populated sections table), and proves the projection equal to
    the standing facts — as (piece, key, record, ordinal) data,
    JSON-normalized on both sides — before it returns."""
    with conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {schema.SCHEMA}.sections")
        if cur.fetchone()[0]:
            raise SectionsError(
                "The sections table already stands populated: the "
                "facts crossing has run. Nothing was written."
            )
        cur.execute(
            f"""SELECT piece_id, fact_key, record::text, ordinal
                FROM {schema.SCHEMA}.facts ORDER BY piece_id, ordinal"""
        )
        standing = [
            (r[0], r[1], json.loads(r[2]), r[3]) for r in cur.fetchall()
        ]
        cur.executemany(
            f"""INSERT INTO {schema.SCHEMA}.sections
                (piece_id, slug, ordinal, body, document, statement_id)
                VALUES (%s, %s, %s, %s, %s::json, NULL)""",
            [
                (piece_id, key, ordinal, *value_to_row(record))
                for piece_id, key, record, ordinal in standing
            ],
        )
    projected = current_triples(conn)
    mine = sorted(
        (p, k, json.dumps(factsio.json_normalize(r), sort_keys=True), o)
        for p, k, r, o in projected
    )
    theirs = sorted(
        (p, k, json.dumps(factsio.json_normalize(r), sort_keys=True), o)
        for p, k, r, o in standing
    )
    if mine != theirs:
        raise SectionsError(
            "The crossing's projection differs from the standing "
            "facts: the decomposition is not equal, and the "
            "transaction stands uncommitted for the caller to "
            "roll back. Nothing was written."
        )
    return {"facts": len(standing), "sections": len(projected)}


def drop_facts(conn) -> None:
    """The landing's final act: drop the stopgap facts table. Runs
    only on the landing's own call, after the render from the new
    schema has proved byte-identical — never from ``schema.apply``,
    so no route invocation can take the old table down or stand it
    back up."""
    with conn.cursor() as cur:
        cur.execute(f"DROP TABLE IF EXISTS {schema.SCHEMA}.facts")
