from __future__ import annotations


"""Naming the layer's standing connections (GR #1692).

The specimen this answers: the deployment's consumers
accumulated Postgres connections until the database
refused opens (98 of 100 slots, 2026-12-21), and the
pile was invisible until the refusal — no consumer's
count could be read anywhere. The new deployment's
consumers cured the leak's paths at their sources, but
carried no stated bound and no name: at this build's
census every client backend on the layer's database
stood unnamed, so no consumer's standing count could
be read from the server side at all, and two backends
older than the whole current consumer generation
stood attributable to nothing.

The cure's first half stands here: every standing
connection the layer holds names itself, through its
``application_name``, at the moment its holder stands
it — the WakeReread consumers at their listen, the
pool and the Monitor's sink as their connection is
handed to them, the serve at its connects. A
consumer's standing count is then a server-side read
(``pg_stat_activity``, grouped by the name), and the
read layer's bound branch
(:mod:`gameright.signal.domainread.conditions_sql_connections`)
pictures any name standing over its stated bound.

The name is set on the session, outside any cycle's
transaction: where the connection stands idle, the
naming commits in the act, so the name is the
session's standing value and a cycle's rollback
reverts to it, never past it. Where a transaction
already stands, the naming rides it — the value is
the backend's reported name from the act itself, and
the standing transaction's own close carries it.
"""


def name_connection(db, name: str) -> None:
    """Stand ``name`` as the connection's
    ``application_name``, in the form the module
    states: set on the session, committed in the act
    where no transaction already stands."""
    from psycopg.pq import TransactionStatus

    idle = (getattr(db, "autocommit", False)
            or db.info.transaction_status
            == TransactionStatus.IDLE)
    db.execute(
        "SELECT set_config('application_name', %s, false)",
        (name,))
    if idle and not getattr(db, "autocommit", False):
        db.commit()


def connection_name(db) -> str:
    """The connection's standing application_name,
    read back — the pool's per-cycle construction
    names its connection only where the name does
    not already stand."""
    row = db.execute(
        "SELECT current_setting('application_name')", ()
    ).fetchone()
    return row[0] if row else ""


def is_driver_connection(db) -> bool:
    """Whether the object handed in is a database
    driver's own connection — the naming's subject.
    A unit double has no backend standing behind
    it, so there is nothing to name: the Monitor's
    sink is handed doubles by its unit specimens
    and driver connections by its deployments, and
    the naming stands exactly where a backend
    stands."""
    try:
        import psycopg
    except ModuleNotFoundError:
        return False
    return isinstance(db, psycopg.Connection)
