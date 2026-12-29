"""The signal test kits' one DSN form (GR #2632).

Every Postgres specimen family in this tree reads its base
DSN from one env name, ``GAMERIGHT_TEST_POSTGRES_DSN``,
carrying a URL conninfo — the deployment's own DSN shape —
and derives its scratch database's DSN by the one
derivation homed here: psycopg's ``conninfo.make_conninfo``
over the base, with the scratch database created under the
base through this kit's acts. A kit names its own scratch
database; the form is the kit's shared machinery, so no
family carries its own rewrite of the base again.

The skip shape is part of the form: a family that does not
run names why — the env unset, the driver missing, the
named server not answering — in the standing reasons, so a
green summary never silently covers a family that ran
nothing.
"""

from __future__ import annotations

import os
import unittest


DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


def base_dsn() -> str:
    """The base DSN the run names, or a skip naming why
    none stands."""
    dsn = os.environ.get(DSN_ENV, "")
    if not dsn:
        raise unittest.SkipTest(
            f"{DSN_ENV} is not set — no Postgres server"
            " stands for this proof")
    return dsn


def _psycopg():
    """The driver, or a skip naming its absence — every
    act in this kit routes through here, so no family
    errors bare on a missing driver."""
    try:
        import psycopg
    except ImportError:
        raise unittest.SkipTest(
            "psycopg is not installed — the postgres extra"
            " is the cure")
    return psycopg


def scratch_dsn(base: str, scratch: str) -> str:
    """The one derivation: the base with its database
    named ``scratch``."""
    conninfo = _psycopg().conninfo

    return conninfo.make_conninfo(base, dbname=scratch)


def maintenance(base: str):
    """A maintenance connection on the base, or a skip
    naming why none stands."""
    psycopg = _psycopg()
    try:
        return psycopg.connect(
            base, connect_timeout=5, autocommit=True)
    except Exception as exc:
        raise unittest.SkipTest(
            f"the named Postgres server does not answer: {exc}")


def create_scratch(base: str, scratch: str) -> None:
    """Stand the scratch database under the base, fresh:
    any standing database of the name drops first."""
    sql = _psycopg().sql

    maint = maintenance(base)
    try:
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(scratch)))
        maint.execute(create.format(sql.Identifier(scratch)))
    finally:
        maint.close()


def drop_scratch(base: str, scratch: str) -> None:
    """Drop the scratch database, terminating its backends
    first so a lingering connection cannot hold it."""
    sql = _psycopg().sql

    maint = maintenance(base)
    try:
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM"
            " pg_stat_activity WHERE datname = %s",
            (scratch,))
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(scratch)))
    finally:
        maint.close()
