"""The design database's store: the write route and the reads
(GR #2750).

The write route is the reflex's destination: a design note arising
anywhere in the chain is dispatched here in the act it arises, as one
row written whole in one transaction — the layer's own write
discipline, carried to the design schema. The home is derived in the
act: the dispatcher names the piece the note settles or opens, the
store checks it against the standing pieces, and a piece that does
not stand is refused in plain words — standing a piece up is the
census's or the scaffold's act, never a silent insert on the note's
way through.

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

from . import schema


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
