"""The server-administration leg (GR #2420, slice 5's
standing cure): a deployment's PostgreSQL server-level
configuration — its settings and its extensions — stands
as declared lines in the deployment's own configuration,
applied idempotently by a named act, never by a hand in a
window.

The defect this cures stood priced on GR #2420's face:
the deployment had no standing non-admin route to its
own database server's service or server-level
configuration, so installing one extension took a
bootstrap window and the Author's hand at a credential
prompt. The bootstrap created the dedicated admin role
and set its credential into the deployment's credential
store (``admin-dsn.txt``, beside the domain DSN's file);
this leg is what reads it, in the deployment's own
cycles, from here on.

The declared lines stand in ``server-config.json`` in
the deployment directory, beside ``deployment.json``:

    {
      "service": "postgresql-x64-15",
      "restart_argv": ["powershell.exe", "-NoProfile",
                       "-Command", "Restart-Service postgresql-x64-15"],
      "settings": {"shared_preload_libraries": "pg_stat_statements"},
      "extensions": [
        {"name": "pg_stat_statements",
         "grants": [{"role": "gameright_signal",
                     "membership": "pg_read_all_stats"}]}
      ]
    }

The apply is idempotent: a setting is set only where
the pending line differs, an extension created only
where it does not stand, a grant given only where the
membership is not held. A change to a postmaster-context
setting owes a service restart; the act takes it in the
same act through the restart route it is handed (the
command builds it from the declared ``restart_argv``),
and where no route stands the act refuses in plain
words naming the owed restart — the applied lines stand
applied, and the refusal says exactly that, so no
half-applied state ever stands silent. The act's
evidence is its read-back: the running settings, the
extensions with their versions, the grants held. The
admin credential is read in-process from the drop and
is never printed, logged, or carried in a result.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

DECLARED_FILE = "server-config.json"
ADMIN_DROP = "admin-dsn.txt"


class ServerConfigRefusal(Exception):
    """The plain-words refusal the command answers with."""


@dataclass
class DeclaredExtension:
    name: str
    grants: tuple[tuple[str, str], ...] = ()


@dataclass
class DeclaredServer:
    service: str = ""
    restart_argv: tuple[str, ...] = ()
    settings: dict = field(default_factory=dict)
    extensions: tuple[DeclaredExtension, ...] = ()


@dataclass
class ServerConfigResult:
    changed: list[str] = field(default_factory=list)
    restart_taken: str = ""
    settings: dict = field(default_factory=dict)
    extensions: dict = field(default_factory=dict)
    grants: list[tuple[str, str, bool]] = field(default_factory=list)


def load_declared(root: str) -> DeclaredServer:
    """The deployment's declared server lines, or the
    refusal that names their absence."""
    path = Path(root) / DECLARED_FILE
    if not path.exists():
        raise ServerConfigRefusal(
            "the deployment declares no server lines: "
            f"{DECLARED_FILE} does not stand in the "
            "deployment directory — the server-administration "
            "leg reads the deployment's declared lines from "
            "it (its service, its settings, its extensions)")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ServerConfigRefusal(
            f"the declared server lines do not read: {exc}")
    extensions = []
    for entry in raw.get("extensions", []):
        grants = tuple(
            (str(grant["role"]), str(grant["membership"]))
            for grant in entry.get("grants", []))
        extensions.append(DeclaredExtension(
            name=str(entry["name"]), grants=grants))
    return DeclaredServer(
        service=str(raw.get("service", "")),
        restart_argv=tuple(
            str(arg) for arg in raw.get("restart_argv", [])),
        settings={str(key): str(value)
                  for key, value in raw.get("settings", {}).items()},
        extensions=tuple(extensions),
    )


def read_admin_dsn(root: str) -> str:
    """The deployment's admin credential, read from its
    drop in the deployment's credential store. The value
    is returned to the caller in-process only; it is
    never printed. No drop standing is the refusal that
    names the bootstrap window as the cure."""
    path = Path(root) / ADMIN_DROP
    if not path.exists():
        raise ServerConfigRefusal(
            "the deployment carries no admin credential: "
            f"{ADMIN_DROP} does not stand in the deployment "
            "directory — the bootstrap window is the cure "
            "(the dedicated admin role created, its "
            "credential set by the Author's hand into the "
            "deployment's credential store, GR #2420)")
    return path.read_text(encoding="utf-8").strip()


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
