from __future__ import annotations
from dataclasses import dataclass
from ..domainwrite import DOMAIN_CHANNEL, domain_payload
from .screening import process_text


@dataclass(frozen=True)
class IngressReceipt:
    """One receive act's record: the row it stands on,
    the flags and screen classes its processing landed,
    and the writes performed — empty when a redelivery
    found its row standing and wrote nothing."""

    row_id: int
    source_ref: str
    flags: tuple[str, ...]
    screened: tuple[str, ...]
    writes: tuple[str, ...]


class AuthorIngress:
    """The Author's ingress route over one Postgres
    connection. One receive at a time: each call is one
    input's transaction — its processing, its row, its
    notice fired inside the transaction (delivered at
    commit) — and a failure rolls the whole act back, so
    an input lands whole or not at all. The connection
    is the caller's; this module stands no store of its
    own over it (the write side's form). The route's
    gist condenser may be named at the stand: the
    model condenser, where a caller engages a model;
    unnamed, the processing runs the route's standing
    extractive clause condenser."""

    def __init__(self, db, gist=None):
        self.db = db
        self.gist = gist

    def receive(self, source_ref: str, raw_text: str) -> IngressReceipt:
        """One piece of her input through the route: the
        processing run, the processed text stored in
        ``sanitized_texts`` under the ledger entry's ref,
        and the domain channel noticed with the row's key
        — in one transaction. A receive naming a ledger
        entry whose row already stands returns that row's
        receipt and writes nothing: the row is the record
        of that entry's processing, and a redelivery is
        not a second processing."""
        processed = process_text(raw_text, self.gist)
        try:
            row = self.db.execute(
                "SELECT id, flags FROM sanitized_texts"
                " WHERE source_ref = %s ORDER BY id LIMIT 1",
                (source_ref,),
            ).fetchone()
            if row is not None:
                self.db.commit()
                return IngressReceipt(
                    row_id=row[0], source_ref=source_ref,
                    flags=tuple(row[1]), screened=processed.screened,
                    writes=())
            row_id = self.db.execute(
                "INSERT INTO sanitized_texts (source_ref, body, flags)"
                " VALUES (%s, %s, %s) RETURNING id",
                (source_ref, processed.body, list(processed.flags)),
            ).fetchone()[0]
            self.db.execute(
                "SELECT record_notice(%s, %s)",
                (DOMAIN_CHANNEL,
                 domain_payload("sanitized_texts", row_id, source_ref)))
            self.db.commit()
        except Exception:
            try:
                self.db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; the original failure is the record
            raise
        return IngressReceipt(
            row_id=row_id, source_ref=source_ref,
            flags=processed.flags, screened=processed.screened,
            writes=("sanitized_text.insert",))


def display_texts(db, *, livestream_since=None,
                  limit: int = 20) -> list[dict]:
    """The page's read of the route's output: the newest
    stored texts, from ``sanitized_texts`` only — never
    the source rows the texts were generated from — and
    only the texts standing at or after the open
    livestream period's start (GR #3212, design
    statement 118): the caller derives the period from
    the record (``livestream_periods``, through the
    read layer) and states its start here; no period
    standing open states no start, and the read
    returns nothing — off means absent, and no
    placeholder stands in its place. This read sets
    nothing and reads no table but the texts."""
    if livestream_since is None:
        return []
    rows = db.execute(
        "SELECT id, source_ref, body, flags, created_at"
        " FROM sanitized_texts WHERE created_at >= %s"
        " ORDER BY id DESC LIMIT %s",
        (livestream_since, limit),
    ).fetchall()
    return [
        {
            "id": row[0],
            "source_ref": row[1],
            "body": row[2],
            "flags": list(row[3]),
            "created_at": row[4].isoformat() if row[4] else None,
        }
        for row in rows
    ]


def replay_texts(db, *, at, limit: int = 20) -> list[dict]:
    """The replay's read of the route's output (GR
    #3216, under statement 118's amendment): the
    stored texts standing at or before the scrubbed
    moment whose own moments fall inside a recorded
    livestream period — a text inside a period
    replays at the moments that period covers, and a
    text outside every period is excluded at every
    moment, because the recording was never gated
    and the retro read is where the gate stands.
    The periods are read from the record in this
    read (``livestream_periods`` is the mode's whole
    standing); nothing is stated by the caller but
    the moment, and nothing is set. The shape is
    :func:`display_texts`' own, so the page renders
    a replayed direction exactly as a live one."""
    rows = db.execute(
        "SELECT t.id, t.source_ref, t.body, t.flags, t.created_at"
        " FROM sanitized_texts t"
        " WHERE t.created_at <= %s"
        " AND EXISTS ("
        "     SELECT 1 FROM livestream_periods p"
        "     WHERE t.created_at >= p.started_at"
        "       AND (p.ended_at IS NULL"
        "            OR t.created_at < p.ended_at))"
        " ORDER BY t.id DESC LIMIT %s",
        (at, limit),
    ).fetchall()
    return [
        {
            "id": row[0],
            "source_ref": row[1],
            "body": row[2],
            "flags": list(row[3]),
            "created_at": row[4].isoformat() if row[4] else None,
        }
        for row in rows
    ]
