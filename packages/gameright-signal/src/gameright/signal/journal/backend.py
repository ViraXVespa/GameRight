from __future__ import annotations
import re
from pathlib import Path
from .sqlite import SqliteJournal


#: The leading keywords of a psycopg keyword conninfo — the DSN's
#: second stated form (``host=… dbname=…``), the form
#: ``conninfo.make_conninfo`` itself produces. A journal reference
#: opening with one of these assignments names the Postgres store
#: as surely as a ``postgres://`` URI does; before the cure the
#: conninfo form fell through to the JSONL store — a silent
#: misroute on setup's own path, which opens through here.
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
    opening with a known assignment) names the Postgres store; a
    ``.db``/``.sqlite``/``.sqlite3`` path the settled SQLite store;
    any other path the JSONL store. The store is the deployment's
    declared choice (§13 item 1); ``open_journal`` opens what this
    verdict names."""
    text = str(target)
    if text.startswith(("postgres://", "postgresql://")) or _CONNINFO_HEAD.match(text):
        return "postgres"
    if Path(text).suffix in (".db", ".sqlite", ".sqlite3"):
        return "sqlite"
    return "jsonl"


def open_journal(path: str | Path):
    """Open the journal the deployment declares, as
    ``journal_backend_for`` names it: the Postgres backend
    (GR #1091) for a DSN in either form, the settled SQLite store
    for a ``.db``/``.sqlite`` path, the JSONL store otherwise.
    The interface is identical either way."""
    backend = journal_backend_for(path)
    if backend == "postgres":
        from ..journal_postgres import PostgresJournal

        return PostgresJournal(str(path))
    p = Path(path)
    if backend == "sqlite":
        return SqliteJournal(p)
    from ..journal_jsonl import JsonlJournal

    return JsonlJournal(p)
