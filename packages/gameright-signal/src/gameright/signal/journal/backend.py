from __future__ import annotations
import re
from pathlib import Path


#: The leading keywords of a psycopg keyword conninfo — the DSN's
#: second stated form (``host=… dbname=…``), the form
#: ``conninfo.make_conninfo`` itself produces. A reference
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
    """The store a reference names — ``"postgres"``, ``"sqlite"``
    or ``"jsonl"`` — read from the reference alone, no store
    opened. A Postgres DSN in either of psycopg's forms
    (a ``postgres://``/``postgresql://`` URI, or a keyword conninfo
    opening with a known assignment) names PostgreSQL; a
    ``.db``/``.sqlite``/``.sqlite3`` path the SQLite store; any
    other path the JSONL store. The verdict stands as the
    classifier the domain surfaces read references with: setup
    refuses a non-Postgres DSN by it, and the typed store
    refuses a non-Postgres reference by it. No store opens
    here — the journal stores stand archived (GR #2037) and
    the journal read path stands retired (GR #2212); the
    system's store is the domain layer on PostgreSQL."""
    text = str(target)
    if text.startswith(("postgres://", "postgresql://")) or _CONNINFO_HEAD.match(text):
        return "postgres"
    if Path(text).suffix in (".db", ".sqlite", ".sqlite3"):
        return "sqlite"
    return "jsonl"
