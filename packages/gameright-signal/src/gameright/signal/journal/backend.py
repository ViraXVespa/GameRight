from __future__ import annotations
import re
from pathlib import Path


#: The leading keywords of a psycopg keyword conninfo — the DSN's
#: second stated form (``host=… dbname=…``), the form
#: ``conninfo.make_conninfo`` itself produces. A journal reference
#: opening with one of these assignments names PostgreSQL as
#: surely as a ``postgres://`` URI does.
_CONNINFO_HEADS = (
    "host", "hostaddr", "port", "dbname", "user", "password",
    "passfile", "connect_timeout", "options", "application_name",
    "sslmode", "sslcert", "sslkey", "sslrootcert", "service",
    "target_session_attrs", "load_balance_hosts", "channel_binding",
    "gssencmode", "krbsrvname",
)


_CONNINFO_HEAD = re.compile(
    r"^(?:" + "|".join(_CONNINFO_HEADS) + r")\s*=", re.IGNORECASE
)


def journal_backend_for(target: str | Path) -> str:
    """The store a journal reference names — ``"postgres"``,
    ``"sqlite"`` or ``"jsonl"`` — read from the reference alone,
    no store opened. A Postgres DSN in either of psycopg's forms
    (a ``postgres://``/``postgresql://`` URI, or a keyword conninfo
    opening with a known assignment) names PostgreSQL; a
    ``.db``/``.sqlite``/``.sqlite3`` path the SQLite store; any
    other path the JSONL store. Since GR #2037 the verdict names
    a store that stands archived; it stands here as the shape
    the dispatch's refusal and the surviving readers name."""
    text = str(target)
    if text.startswith(("postgres://", "postgresql://")) or _CONNINFO_HEAD.match(text):
        return "postgres"
    if Path(text).suffix in (".db", ".sqlite", ".sqlite3"):
        return "sqlite"
    return "jsonl"


def open_journal(path: str | Path):
    """Refuse the open, in contract form (GR #2037).

    Every journal store stands archived out of the live tree —
    the SQLite and JSONL stores, and the journal's Postgres
    store with them — preserved on the archive branch
    ``archive/journal-stores-2037``. The system's store is the
    domain layer on PostgreSQL; a deployment's database is
    read by the domain commands, and no journal opens here.
    The refusal names the store the reference names, never
    the reference itself (it may be a DSN)."""
    backend = journal_backend_for(path)
    if backend == "postgres":
        raise ValueError(
            "the journal's Postgres store stands archived "
            "(GR #2037): the domain layer on PostgreSQL is the "
            "system's store, and a deployment's database is "
            "read by the domain commands"
        )
    raise ValueError(
        f"the {backend} journal store stands archived "
        "(GR #2037): the domain layer on PostgreSQL is the "
        "system's store, and no journal opens from a file "
        "reference"
    )
