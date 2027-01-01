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

The fact route (``state_section``) is the same form one stratum
down: one fact record stated or restated whole on its piece, as a
section under an establishing statement the route writes in the
same transaction — the missing leg the redesign named (design
§12.6), since landed. The record is judged against the fact
stratum's standing form and the piece's own file's carriage before
anything is written; a restatement appends a newer section row
(sections are append-only; the current set is a derivation), and
the return names the record it supersedes.

Reach: the shared PostgreSQL server answers directly over the
tailnet (the corrected ground on GR #2750's face), so a desk or a
build writes through its own connection. The DSN stands in
``GAMERIGHT_DESIGN_DSN``; where it is silent the domain layer's
``GAMERIGHT_DOMAIN_DSN`` names the same server and stands in — the
design schema lives in that database, beside the signal layer's
tables. Where the caller's environment names neither, the route
finds its standing env where the deployment keeps it (GR #3038):
the deployment's env file, sought in the deployment's standing
places — so the route runs bare, without the operator sourcing
the file by hand in every invocation. An explicitly set variable
stands exactly as it stands: the discovery fills an absence, it
never overrides a presence.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from . import factsio, schema, sections


class DesignDbError(Exception):
    """A refusal in plain words: the caller prints it as it stands."""


#: The file the signal deployment keeps its standing environment
#: in: the design route's discovery target (GR #3038).
_DEPLOYMENT_ENV_FILE = "domain-pg.env"

#: The two names the discovery reads, in the environment's own
#: precedence: the design DSN first, the domain layer's as the
#: same-server stand-in.
_DSN_NAMES = ("GAMERIGHT_DESIGN_DSN", "GAMERIGHT_DOMAIN_DSN")


def _deployment_dirs(env: dict) -> list[Path]:
    """The deployment's standing places, in the order the discovery
    seeks its env file: the directory ``GAMERIGHT_SIGNAL_DEPLOYMENT``
    names (the deployment's own declared place — the idiom the
    pr-verify route already reads), the guided form's default place
    in the home directory, and the house's standing coordination
    place. A directory named twice is sought once."""
    home = Path(env.get("HOME") or Path.home())
    dirs: list[Path] = []
    named = (env.get("GAMERIGHT_SIGNAL_DEPLOYMENT") or "").strip()
    if named:
        dirs.append(Path(named).expanduser())
    dirs.append(home / "signal-deployment")
    dirs.append(home / "workspace" / "coordination" / "signal-deployment")
    seen: list[Path] = []
    for directory in dirs:
        if directory not in seen:
            seen.append(directory)
    return seen


def _env_file_dsn(path: Path) -> str | None:
    """The DSN a deployment env file names, or None: the file's
    ``GAMERIGHT_DESIGN_DSN`` first, its ``GAMERIGHT_DOMAIN_DSN`` as
    the same-server stand-in, read from ``NAME=value`` lines (an
    ``export`` prefix and surrounding quotes tolerated). Only those
    two names are read; no value read here is printed or logged
    anywhere. An unreadable or absent file names nothing."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return None
    found: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        if name.startswith("export "):
            name = name[len("export "):].strip()
        if name not in _DSN_NAMES:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if value:
            found[name] = value
    for name in _DSN_NAMES:
        if found.get(name):
            return found[name]
    return None


def resolve_dsn(env: dict | None = None) -> str:
    """The design database's DSN, or a refusal in plain words.

    The environment first: ``GAMERIGHT_DESIGN_DSN``, then the
    domain layer's DSN as the same-server fallback — an explicitly
    set variable stands exactly as it stands. Where the environment
    names neither, the deployment's env file is sought in the
    deployment's standing places (:func:`_deployment_dirs`), and
    the first file naming a DSN supplies it. No DSN anywhere is a
    plain-words refusal naming what was sought, never a silent
    default to some other store.
    """
    env = os.environ if env is None else env
    dsn = env.get("GAMERIGHT_DESIGN_DSN") or env.get("GAMERIGHT_DOMAIN_DSN")
    if dsn:
        return dsn
    places = _deployment_dirs(env)
    for directory in places:
        found = _env_file_dsn(directory / _DEPLOYMENT_ENV_FILE)
        if found:
            return found
    raise DesignDbError(
        "No design database is named: neither GAMERIGHT_DESIGN_DSN "
        "nor GAMERIGHT_DOMAIN_DSN stands in the environment, and no "
        f"deployment env file ({_DEPLOYMENT_ENV_FILE}) naming one "
        "stands in the deployment's standing places ("
        + ", ".join(str(directory) for directory in places)
        + "). Set one of the variables to the shared PostgreSQL "
        "server's DSN, or stand the deployment's env file in one of "
        "those places. Nothing was written."
    )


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
    adoption: str = "boundary",
) -> int:
    """Dispatch one design note to its row, in the act it arises.

    The piece must stand (the schema's foreign key is the backstop;
    this read names the refusal in plain words first). The row is
    written whole in the caller's transaction and its id returned.
    The adoption naming is stated at the write (statement 112;
    GR #3060): ``boundary`` unless the dispatch names
    ``immediate`` — a naming outside the vocabulary is refused
    in plain words before anything is written.
    """
    if kind not in schema.STATEMENT_KINDS:
        raise DesignDbError(
            f"Unknown statement kind {kind!r}: the kinds are "
            + ", ".join(schema.STATEMENT_KINDS)
            + ". Nothing was written."
        )
    if adoption not in schema.ADOPTIONS:
        raise DesignDbError(
            f"Unknown adoption naming {adoption!r}: the namings are "
            + ", ".join(schema.ADOPTIONS)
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
                (piece_id, kind, body, standing, source, author,
                 supersedes_id, adoption)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (piece_id, kind, body, standing, source, author,
             supersedes_id, adoption),
        )
        return cur.fetchone()[0]


#: A list-grained record's key: its ordinal in brackets, the grain
#: ``factsio.split_records`` states. A standing key of this form may
#: be restated; a new one is the crossing's act, not the route's —
#: a list's positions are stated whole by its file, and inserting
#: one record re-ordinals the tail behind it.
_LIST_KEY = re.compile(r"^\[\d+\]$")


def state_section(
    conn,
    *,
    piece_path: str,
    fact_key: str,
    record,
    ordinal: int | None = None,
    statement_kind: str = "note",
    statement_body: str = "",
    source: str = "",
    author: str = "",
) -> dict:
    """State one fact record whole on its piece, or restate the
    record standing at its key — as a section under an establishing
    statement (GR #2972; design §12.6).

    The piece must stand and be a fact piece; the key must be a
    mapping key, or the key of a list-grained record already
    standing. The record is judged before anything is written: it
    must be JSON-carried data, and the piece's file form must carry
    it among the piece's standing records — the judgment is the
    render's own dump, run in memory over the substituted rows, so
    a record the file cannot carry is refused in the writer's words
    and nothing is written.

    The write is two rows in the caller's transaction: the
    establishing statement (its kind and body the caller's, or a
    mechanical body naming the act where the caller names none)
    and the section itself, appended — never an in-place edit, so
    the record's history stands in its rows and the current set is
    the derivation's to read. A restatement names the record it
    supersedes in the return: the standing record the new section
    succeeds, read before the write.

    Returns the stated section's identity and the superseded
    record: ``{"id", "statement", "piece", "key", "record",
    "supersedes"}``, where ``supersedes`` is the prior record at
    the key, or None where the route stated a new one. Runs in the
    caller's transaction.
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
    standing = [
        (key, rec, ordi)
        for pid, key, rec, ordi in sections.current_triples(conn)
        if pid == piece_id
    ]
    mine = next((s for s in standing if s[0] == fact_key), None)
    if mine is None and _LIST_KEY.match(fact_key):
        raise DesignDbError(
            f"{fact_key!r} is a list-grained key and no record stands "
            "at it: a list's positions are stated whole by its file's "
            "crossing — one record inserted re-ordinals the tail. "
            "Restate a standing list record by its key, or cross the "
            "piece. Nothing was written."
        )
    triples = list(standing)
    if mine is None:
        new_ordinal = (
            ordinal
            if ordinal is not None
            else (max((ordi for _, _, ordi in standing), default=-1) + 1)
        )
        triples.append((fact_key, record, new_ordinal))
        supersedes = None
    else:
        new_ordinal = ordinal if ordinal is not None else mine[2]
        triples = [
            (key, record if key == fact_key else rec,
             new_ordinal if key == fact_key else ordi)
            for key, rec, ordi in triples
        ]
        supersedes = mine[1]
    try:
        factsio.dump_fact_file(piece_path, factsio.join_records(triples))
    except factsio.FactsIoError as exc:
        raise DesignDbError(
            f"The piece's file form cannot carry this record: {exc} "
            "Nothing was written."
        ) from exc
    body = statement_body or (
        f"Stated fact {fact_key!r} on {piece_path} through the "
        "design-fact route."
    )
    statement_id = dispatch_note(
        conn,
        piece_path=piece_path,
        kind=statement_kind,
        body=body,
        source=source,
        author=author,
    )
    body_text, document_text = sections.value_to_row(record)
    with conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {schema.SCHEMA}.sections
                (piece_id, slug, ordinal, body, document, statement_id)
                VALUES (%s, %s, %s, %s, %s::json, %s) RETURNING id""",
            (piece_id, fact_key, new_ordinal, body_text, document_text,
             statement_id),
        )
        section_id = cur.fetchone()[0]
    return {
        "id": section_id,
        "statement": statement_id,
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
    # The facts are the current sections, projected back to the
    # fact shape the snapshot and the render carry — the schema's
    # form changed at the crossing (GR #2972); the render's did not.
    facts = [
        {"piece_id": pid, "key": key, "record": rec, "ordinal": ordi}
        for pid, key, rec, ordi in sections.current_triples(conn)
    ]
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT s.id, s.piece_id, s.kind, s.body, d.standing,
                       s.source, s.author, s.supersedes_id, s.adoption,
                       s.created_at
                FROM {schema.SCHEMA}.statements s
                JOIN {schema.SCHEMA}.statement_standings d ON d.id = s.id
                ORDER BY s.id"""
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
                "adoption": r[8],
                "created_at": r[9].isoformat() if r[9] is not None else None,
            }
            for r in cur.fetchall()
        ]
    return {"pieces": pieces, "facts": facts, "statements": statements}
