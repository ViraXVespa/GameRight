"""The server-administration leg's apply (GR #2420,
slice 5): the declared lines (serverconfig.py) applied
to the server, idempotently, with the owed restart
taken in the same act and the standing state read back
as the act's evidence.
"""
from __future__ import annotations

import time

from .serverconfig import (
    DECLARED_FILE,
    DeclaredServer,
    ServerConfigRefusal,
    ServerConfigResult,
)


def _pending_settings(conn, names: list[str]) -> dict:
    """Each named setting's pending value — the value
    that stands after a restart: the auto.conf line where
    one stands, else the running value — with its
    context, from the server's own record."""
    row = conn.execute(
        "SELECT pg_read_file('postgresql.auto.conf')").fetchone()
    pending: dict[str, str] = {}
    for line in (row[0] or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        pending[key.strip()] = value.strip().strip("'")
    rows = conn.execute(
        "SELECT name, setting, context FROM pg_settings"
        " WHERE name = ANY(%s)", (names,)).fetchall()
    return {
        name: (pending.get(name, setting), context)
        for name, setting, context in rows
    }


def apply_server_config(connect, declared: DeclaredServer,
                        restart=None) -> ServerConfigResult:
    """Apply the declared lines through admin connections
    the ``connect`` factory opens (dbname -> connection,
    autocommit), and read the standing state back as the
    act's evidence. ``restart`` is the act that restarts
    the server, or None where no route stands."""
    import psycopg
    from psycopg import sql

    result = ServerConfigResult()
    conn = connect()
    start_before = conn.execute(
        "SELECT pg_postmaster_start_time()").fetchone()[0]
    standing = _pending_settings(conn, list(declared.settings))
    running = {
        name: conn.execute(
            "SELECT setting FROM pg_settings WHERE name = %s",
            (name,)).fetchone()[0]
        for name in declared.settings
    }
    for name, value in declared.settings.items():
        current, _context = standing[name]
        if current != value:
            conn.execute(sql.SQL("ALTER SYSTEM SET {} = {}").format(
                sql.Identifier(name), sql.Literal(value)))
            result.changed.append(
                f"setting {name}: {current!r} -> {value!r}")
    # A restart is owed wherever a postmaster-context
    # setting's running value will not stand as declared
    # once this act's lines are in — whether this act
    # changed the line, or an earlier act left it applied
    # and unrestarted behind it.
    restart_owed = any(
        standing[name][1] == "postmaster" and running[name] != value
        for name, value in declared.settings.items())
    for extension in declared.extensions:
        row = conn.execute(
            "SELECT extversion FROM pg_extension WHERE extname = %s",
            (extension.name,)).fetchone()
        if row is None:
            conn.execute(sql.SQL("CREATE EXTENSION {}").format(
                sql.Identifier(extension.name)))
            result.changed.append(
                f"extension {extension.name}: created")
        for role, membership in extension.grants:
            held = conn.execute(
                "SELECT pg_has_role(%s, %s, 'member')",
                (role, membership)).fetchone()[0]
            if not held:
                conn.execute(sql.SQL("GRANT {} TO {}").format(
                    sql.Identifier(membership), sql.Identifier(role)))
                result.changed.append(
                    f"grant {membership} to {role}")
    conn.close()
    if restart_owed:
        if restart is None:
            raise ServerConfigRefusal(
                "the declared lines stand applied and a "
                "service restart is owed that this act "
                "cannot take: a postmaster-context setting "
                "changed, and no restart route stands — "
                "name the deployment's restart route "
                f"(restart_argv in {DECLARED_FILE}) or take "
                "the restart and run the command again; "
                "its read-back then proves the whole")
        restart()
        deadline = time.time() + 120
        while True:
            try:
                conn = connect()
                start_after = conn.execute(
                    "SELECT pg_postmaster_start_time()").fetchone()[0]
                if start_after != start_before:
                    result.restart_taken = str(start_after)
                    break
                conn.close()
            except psycopg.OperationalError:
                pass
            if time.time() > deadline:
                raise ServerConfigRefusal(
                    "the restart was taken and the server "
                    "did not answer with a new postmaster "
                    "start inside 120 seconds — the applied "
                    "lines stand applied; read the server's "
                    "standing before running the command again")
            time.sleep(1)
    else:
        conn = connect()
    for name in declared.settings:
        result.settings[name] = conn.execute(
            "SELECT setting FROM pg_settings WHERE name = %s",
            (name,)).fetchone()[0]
    for extension in declared.extensions:
        row = conn.execute(
            "SELECT extversion FROM pg_extension WHERE extname = %s",
            (extension.name,)).fetchone()
        result.extensions[extension.name] = row[0] if row else ""
        for role, membership in extension.grants:
            held = conn.execute(
                "SELECT pg_has_role(%s, %s, 'member')",
                (role, membership)).fetchone()[0]
            result.grants.append((role, membership, bool(held)))
    conn.close()
    return result
