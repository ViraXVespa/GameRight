"""The design database's store: the write routes and the reads
(GR #2750; the fact route, GR #2852).

The write routes are the reflex's destinations: a design note
arising anywhere in the chain is dispatched here in the act it
arises, as one row written whole in one transaction — the layer's
own write discipline, carried to the design schema. The home is
derived in the act: the dispatcher names the piece the note settles
or opens, the store checks it against the standing pieces, and a
piece that does not stand is refused in plain words — standing a
piece up is the census's or the scaffold's act, never a silent
insert on the note's way through.

The fact route (``state_fact``) is the same form one stratum down:
one fact record stated or restated whole on its piece, its record
judged against the fact stratum's standing form and the piece's own
file's carriage before anything is written, a restatement naming
the record it supersedes — the row is the record's standing form,
and the supersession is the route's act to name, as a note's
dispatch names the statement it writes.

Reach: the shared PostgreSQL server answers directly over the
tailnet (the corrected ground on GR #2750's face), so a desk or a
build writes through its own connection. The DSN stands in
``GAMERIGHT_DESIGN_DSN``; where it is silent the domain layer's
``GAMERIGHT_DOMAIN_DSN`` names the same server and stands in — the
design schema lives in that database, beside the signal layer's
tables.
"""
from __future__ import annotations

import json
import os
import re

from . import factsio, schema


class DesignDbError(Exception):
    """A refusal in plain words: the caller prints it as it stands."""


def resolve_dsn(env: dict | None = None) -> str:
    """The design database's DSN from the environment, or a refusal.

    ``GAMERIGHT_DESIGN_DSN`` first; the domain layer's DSN as the
    same-server fallback. No DSN anywhere is a plain-words refusal,
    never a silent default to some other store.
    """
    env = os.environ if env is None else env
    dsn = env.get("GAMERIGHT_DESIGN_DSN") or env.get("GAMERIGHT_DOMAIN_DSN")
    if not dsn:
        raise DesignDbError(
            "No design database is named: set GAMERIGHT_DESIGN_DSN "
            "(or GAMERIGHT_DOMAIN_DSN — the same shared server) to the "
            "shared PostgreSQL server's DSN. Nothing was written."
        )
    return dsn


def connect(dsn: str):
    """One connection to the shared server (psycopg, the layer's own
    driver — this package's ``postgres`` extra, as gameright-signal
    declares it)."""
    try:
        import psycopg
    except ImportError as exc:
        raise DesignDbError(
            "The postgres driver is not installed in this environment: "
            "the design database's route needs gameright-doc's "
            "``postgres`` extra (psycopg). Nothing was written."
        ) from exc
    return psycopg.connect(dsn)


def dispatch_note(
    conn,
    *,
    piece_path: str,
    kind: str,
    body: str,
    standing: str = "standing",
    source: str = "",
    author: str = "",
    supersedes_id: int | None = None,
) -> int:
    """Dispatch one design note to its row, in the act it arises.

    The piece must stand (the schema's foreign key is the backstop;
    this read names the refusal in plain words first). The row is
    written whole in the caller's transaction and its id returned.
    """
    if kind not in schema.STATEMENT_KINDS:
        raise DesignDbError(
            f"Unknown statement kind {kind!r}: the kinds are "
            + ", ".join(schema.STATEMENT_KINDS)
            + ". Nothing was written."
        )
    if not body.strip():
        raise DesignDbError("The note's body is empty. Nothing was written.")
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT id FROM {schema.SCHEMA}.pieces WHERE path = %s",
            (piece_path,),
        )
        row = cur.fetchone()
        if row is None:
            raise DesignDbError(
                f"The piece {piece_path} does not stand in the design "
                "database. A note's home must be a standing piece — "
                "stand it up by the census or the scaffold first. "
                "Nothing was written."
            )
        piece_id = row[0]
        cur.execute(
            f"""INSERT INTO {schema.SCHEMA}.statements
                (piece_id, kind, body, standing, source, author, supersedes_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (piece_id, kind, body, standing, source, author, supersedes_id),
        )
        return cur.fetchone()[0]


#: A list-grained record's key: its ordinal in brackets, the grain
#: ``factsio.split_records`` states. A standing key of this form may
#: be restated; a new one is the crossing's act, not the route's —
#: a list's positions are stated whole by its file, and inserting
#: one record re-ordinals the tail behind it.
_LIST_KEY = re.compile(r"^\[\d+\]$")


def state_fact(
    conn,
    *,
    piece_path: str,
    fact_key: str,
    record,
    ordinal: int | None = None,
) -> dict:
    """State one fact record whole on its piece, or restate the
    record standing at its key (GR #2852).

    The piece must stand and be a fact piece; the key must be a
    mapping key, or the key of a list-grained record already
    standing. The record is judged before anything is written: it
    must be JSON-carried data, and the piece's file form must carry
    it among the piece's standing records — the judgment is the
    render's own dump, run in memory over the substituted rows, so
    a record the file cannot carry is refused in the writer's words
    and nothing is written.

    A restatement names the record it supersedes in the return: the
    standing record the route replaced, read before the write. The
    row itself is updated in place — the row is the record's
    standing form, its key and (unless the caller names one) its
    ordinal kept, its ``updated_at`` carrying the act's moment; the
    chain of what a record superseded reads in the route's returns
    and the render's history, as the snapshot's stable order makes
    its diffs read as the rows' changes and nothing else.

    Returns the stated row's identity and the superseded record:
    ``{"id", "piece", "key", "record", "supersedes"}``, where
    ``supersedes`` is the prior record at the key, or None where
    the route stated a new one. Runs in the caller's transaction.
    """
    if not fact_key or not fact_key.strip():
        raise DesignDbError("The fact's key is empty. Nothing was written.")
    try:
        record = factsio.json_normalize(record)
        json.dumps(record, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise DesignDbError(
            f"The record at {fact_key!r} is not JSON-carried data "
            f"({exc.__class__.__name__}): a fact record is a JSON "
            "value — a mapping, a list, or a scalar. Nothing was written."
        ) from exc
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT id, stratum FROM {schema.SCHEMA}.pieces WHERE path = %s",
            (piece_path,),
        )
        row = cur.fetchone()
        if row is None:
            raise DesignDbError(
                f"The piece {piece_path} does not stand in the design "
                "database. A fact's home must be a standing piece — "
                "stand it up by the census or the scaffold first. "
                "Nothing was written."
            )
        piece_id, stratum = row
        if stratum != "fact":
            raise DesignDbError(
                f"The piece {piece_path} is a prose piece: it carries "
                "no fact records — its statements travel the "
                "design-note route. Nothing was written."
            )
        cur.execute(
            f"""SELECT id, fact_key, record::text, ordinal
                FROM {schema.SCHEMA}.facts
                WHERE piece_id = %s ORDER BY ordinal""",
            (piece_id,),
        )
        standing = [
            (r[0], r[1], json.loads(r[2]), r[3]) for r in cur.fetchall()
        ]
    mine = next((s for s in standing if s[1] == fact_key), None)
    if mine is None and _LIST_KEY.match(fact_key):
        raise DesignDbError(
            f"{fact_key!r} is a list-grained key and no record stands "
            "at it: a list's positions are stated whole by its file's "
            "crossing — one record inserted re-ordinals the tail. "
            "Restate a standing list record by its key, or cross the "
            "piece. Nothing was written."
        )
    triples = [(key, rec, ordi) for _, key, rec, ordi in standing]
    if mine is None:
        new_ordinal = (
            ordinal
            if ordinal is not None
            else (max((ordi for _, _, _, ordi in standing), default=-1) + 1)
        )
        triples.append((fact_key, record, new_ordinal))
    else:
        new_ordinal = ordinal if ordinal is not None else mine[3]
        triples = [
            (key, record if key == fact_key else rec,
             new_ordinal if key == fact_key else ordi)
            for key, rec, ordi in triples
        ]
    try:
        factsio.dump_fact_file(piece_path, factsio.join_records(triples))
    except factsio.FactsIoError as exc:
        raise DesignDbError(
            f"The piece's file form cannot carry this record: {exc} "
            "Nothing was written."
        ) from exc
    record_text = json.dumps(record, ensure_ascii=False)
    with conn.cursor() as cur:
        if mine is None:
            cur.execute(
                f"""INSERT INTO {schema.SCHEMA}.facts
                    (piece_id, fact_key, record, ordinal)
                    VALUES (%s, %s, %s::json, %s) RETURNING id""",
                (piece_id, fact_key, record_text, new_ordinal),
            )
            fact_id = cur.fetchone()[0]
            supersedes = None
        else:
            cur.execute(
                f"""UPDATE {schema.SCHEMA}.facts
                    SET record = %s::json, ordinal = %s, updated_at = now()
                    WHERE id = %s""",
                (record_text, new_ordinal, mine[0]),
            )
            fact_id = mine[0]
            supersedes = mine[2]
    return {
        "id": fact_id,
        "piece": piece_path,
        "key": fact_key,
        "record": record,
        "supersedes": supersedes,
    }


def read_snapshot(conn) -> dict:
    """The database's whole standing, as the snapshot's data:
    every piece, its facts, and its statements, in standing order."""
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT id, path, title, stratum, standing
                FROM {schema.SCHEMA}.pieces ORDER BY path"""
        )
        pieces = [
            {
                "id": r[0],
                "path": r[1],
                "title": r[2],
                "stratum": r[3],
                "standing": r[4],
            }
            for r in cur.fetchall()
        ]
        # The record is read as its text (::text): the driver parses
        # a json value where it can, and a string-valued record then
        # comes back indistinguishable from unparsed text — the text
        # form is one form for every record, parsed here once.
        cur.execute(
            f"""SELECT f.piece_id, f.fact_key, f.record::text, f.ordinal
                FROM {schema.SCHEMA}.facts f ORDER BY f.piece_id, f.ordinal"""
        )
        facts = [
            {
                "piece_id": r[0],
                "key": r[1],
                "record": json.loads(r[2]),
                "ordinal": r[3],
            }
            for r in cur.fetchall()
        ]
        cur.execute(
            f"""SELECT s.id, s.piece_id, s.kind, s.body, s.standing,
                       s.source, s.author, s.supersedes_id, s.created_at
                FROM {schema.SCHEMA}.statements s ORDER BY s.id"""
        )
        statements = [
            {
                "id": r[0],
                "piece_id": r[1],
                "kind": r[2],
                "body": r[3],
                "standing": r[4],
                "source": r[5],
                "author": r[6],
                "supersedes_id": r[7],
                "created_at": r[8].isoformat() if r[8] is not None else None,
            }
            for r in cur.fetchall()
        ]
    return {"pieces": pieces, "facts": facts, "statements": statements}
