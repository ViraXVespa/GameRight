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


