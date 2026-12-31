"""The gates registry's store: the DSN route and the connection.

The registry stands on the house's shared PostgreSQL server — the
same server the design database and the layer stand on. The route
mirrors the design database's: ``GAMERIGHT_COORDINATION_DSN``
first; where it is silent the domain layer's
``GAMERIGHT_DOMAIN_DSN`` names the same server and stands in.
"""
from __future__ import annotations

import os


class GateDbError(Exception):
    """A registry problem, in plain words."""


def resolve_dsn(env: dict | None = None) -> str:
    """The DSN naming the shared server, or a refusal in words."""
    env = os.environ if env is None else env
    dsn = env.get("GAMERIGHT_COORDINATION_DSN") or env.get("GAMERIGHT_DOMAIN_DSN")
    if not dsn:
        raise GateDbError(
            "No gates registry is named: set GAMERIGHT_COORDINATION_DSN "
            "(or GAMERIGHT_DOMAIN_DSN — the same shared server) to the "
            "PostgreSQL the coordination schema stands on. Nothing was "
            "read or written."
        )
    return dsn


def connect(env: dict | None = None):
    """A psycopg connection to the shared server."""
    import psycopg

    return psycopg.connect(resolve_dsn(env))
