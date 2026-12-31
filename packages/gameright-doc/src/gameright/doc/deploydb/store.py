"""The deployment state's store: the DSN route and the connection.

The deployment tables stand on the house's shared PostgreSQL server
— the same server the design database, the baselines and the layer
stand on. The route mirrors theirs: ``GAMERIGHT_DEPLOYMENT_DSN``
first; where it is silent the domain layer's
``GAMERIGHT_DOMAIN_DSN`` names the same server and stands in.
"""
from __future__ import annotations

import os


class DeployDbError(Exception):
    """A deployment-state problem, in plain words."""


def resolve_dsn(env: dict | None = None) -> str:
    """The DSN naming the shared server, or a refusal in words."""
    env = os.environ if env is None else env
    dsn = env.get("GAMERIGHT_DEPLOYMENT_DSN") or env.get("GAMERIGHT_DOMAIN_DSN")
    if not dsn:
        raise DeployDbError(
            "No deployment database is named: set GAMERIGHT_DEPLOYMENT_DSN "
            "(or GAMERIGHT_DOMAIN_DSN — the same shared server) to the "
            "PostgreSQL the deployment schema stands on. Nothing was "
            "read or written."
        )
    return dsn


def connect(env: dict | None = None):
    """A psycopg connection to the shared server."""
    import psycopg

    return psycopg.connect(resolve_dsn(env))
