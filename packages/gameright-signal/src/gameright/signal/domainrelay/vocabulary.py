from __future__ import annotations
from dataclasses import dataclass, field
from ..domainwrite import DOMAIN_CHANNEL, domain_payload


#: The relay's own channel: the ask fires it at commit
#: with the entry as its key, the answer fires it the
#: same way — the desks' notice and the waiter's wake
#: are the one signal, read by each side for its own
#: rows.
RELAY_CHANNEL = "gameright_relay"


#: The house's main seat's worker name: the third
#: member of the answer's authority set, beside the
#: targeted worker and its desk root (the desk's
#: proposal on GR #1821's face, standing uncorrected).
MAIN_WORKER_NAME = "Main Chat"


def relay_payload(entry_id: int, key: str) -> str:
    """The relay channel's NOTIFY payload: the domain
    layer's stated key form — the table, the
    entry's id, and the asking worker's name. A key,
    never the record: a woken side re-reads the row."""
    return domain_payload("relay_entries", entry_id, key)


class RelayRefusal(ValueError):
    """A relay act that cannot stand, in plain words:
    a worker or entry the table does not hold, an
    answer from outside the authority set, a resume
    over an unanswered entry. The act names what it
    cannot do rather than half-doing it."""


class RelayTimeout(TimeoutError):
    """A wait cut by its caller's bound — the
    platform's timeout, not the machinery's: the entry
    and the flag stand exactly as they stood, and the
    wait is re-entered by re-firing the ask against
    the same entry."""


@dataclass
class RelayEntry:
    """One exchange as it stands: the ask, its target,
    and — once written — the answer on the same row."""

    id: int
    from_worker_id: int
    from_worker_name: str
    target_worker_id: int
    target_worker_name: str
    message: str
    answer: str | None
    answered_by: int | None
    answered_by_name: str | None
    asked_at: object
    answered_at: object

    @property
    def open(self) -> bool:
        """The exchange stands unanswered."""
        return self.answered_at is None

    @classmethod
    def from_row(cls, row: dict) -> "RelayEntry":
        return cls(
            id=int(row["id"]),
            from_worker_id=int(row["from_worker_id"]),
            from_worker_name=str(row["from_worker_name"]),
            target_worker_id=int(row["target_worker_id"]),
            target_worker_name=str(row["target_worker_name"]),
            message=str(row["message"]),
            answer=row["answer"],
            answered_by=(
                int(row["answered_by"])
                if row["answered_by"] is not None else None
            ),
            answered_by_name=row["answered_by_name"],
            asked_at=row["asked_at"],
            answered_at=row["answered_at"],
        )


_ENTRY_SELECT = """
SELECT e.id, e.from_worker_id, f.name AS from_worker_name,
       e.target_worker_id, t.name AS target_worker_name,
       e.message, e.answer,
       e.answered_by, a.name AS answered_by_name,
       e.asked_at, e.answered_at
FROM relay_entries e
JOIN workers f ON f.id = e.from_worker_id
JOIN workers t ON t.id = e.target_worker_id
LEFT JOIN workers a ON a.id = e.answered_by
"""


def _dict_rows(db, sql, params=()):
    from psycopg.rows import dict_row

    with db.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _worker_row(db, name: str) -> dict | None:
    rows = _dict_rows(
        db,
        "SELECT id, name, parent_id, direction_relay_id"
        " FROM workers WHERE name = %s ORDER BY id LIMIT 1",
        (str(name),),
    )
    return rows[0] if rows else None


def _root_id(db, worker_id: int) -> int:
    """The root of a worker's parentage chain: the
    desk the worker stands under (a desk is the
    workers table's root row)."""
    row = db.execute(
        """
        WITH RECURSIVE chain AS (
            SELECT id, parent_id FROM workers WHERE id = %s
            UNION ALL
            SELECT w.id, w.parent_id
            FROM chain c JOIN workers w ON w.id = c.parent_id
        )
        SELECT id FROM chain WHERE parent_id IS NULL
        """,
        (int(worker_id),),
    ).fetchone()
    return int(row[0])
