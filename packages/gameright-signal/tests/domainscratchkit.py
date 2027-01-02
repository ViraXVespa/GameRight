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


def _stand_state_stubs(base: str, scratch: str) -> None:
    """Stand the cross-schema shapes the read layer's
    conditions composition binds at its creation, in
    a fresh scratch database, as shapes with no rows
    (GR #3148).

    The read layer's conditions composition reads
    State's derivations in place — the State-derived
    standing's branch arms name
    ``state.area_divergences`` and
    ``state.step_divergences`` — and the area arm
    binds the design schema's current codemap rows
    and its routes door-systems rows (the pictured
    row's identity, and the door its ground names),
    so the layer applies whole only where those
    views stand. A
    scratch database stands the views' shapes, in
    the derivations' own column form, over no rows:
    the mirror of the doc suites' ``public.workers``
    stub, which stands the domain table State's
    views read in the same spirit. A suite that
    needs the derivations themselves applies the
    owning schema whole over the stubs — its
    statements are CREATE OR REPLACE VIEW, and they
    replace the stubs in its own act. If the
    derivations' columns ever restate, the failure
    names these stubs, and they restate here, in
    the one place."""
    psycopg = _psycopg()
    conn = psycopg.connect(
        scratch_dsn(base, scratch), autocommit=True)
    try:
        conn.execute("CREATE SCHEMA IF NOT EXISTS state")
        conn.execute("CREATE SCHEMA IF NOT EXISTS design")
        conn.execute(
            "CREATE OR REPLACE VIEW"
            " design.current_codemap_rows"
            " AS SELECT NULL::bigint AS id,"
            " NULL::text AS slug, NULL::text AS system,"
            " NULL::text AS standing,"
            " NULL::timestamptz AS created_at"
            " WHERE FALSE")
        conn.execute(
            "CREATE OR REPLACE VIEW"
            " design.routes_door_systems"
            " AS SELECT NULL::bigint AS id,"
            " NULL::text AS door, NULL::text AS system,"
            " NULL::int AS ordinal WHERE FALSE")
        conn.execute(
            "CREATE OR REPLACE VIEW state.area_divergences"
            " AS SELECT NULL::text AS slug,"
            " NULL::text AS kind, NULL::text AS system,"
            " NULL::text AS row_standing,"
            " NULL::timestamptz AS row_at,"
            " NULL::bigint AS statement_id,"
            " NULL::timestamptz AS statement_at,"
            " NULL::timestamptz AS account_at,"
            " NULL::text AS ground WHERE FALSE")
        conn.execute(
            "CREATE OR REPLACE VIEW state.step_divergences"
            " AS SELECT NULL::bigint AS worker_id,"
            " NULL::text AS worker, NULL::text AS routing,"
            " NULL::int AS ordinal, NULL::text AS unit,"
            " NULL::text AS step_standing,"
            " NULL::text AS actual_steps,"
            " NULL::text AS kind, NULL::text AS ground"
            " WHERE FALSE")
    finally:
        conn.close()


def create_scratch(base: str, scratch: str) -> None:
    """Stand the scratch database under the base, fresh:
    any standing database of the name drops first. The
    fresh database carries the cross-schema shapes
    the conditions composition binds
    (:func:`_stand_state_stubs`), so the read
    layer applies whole on it."""
    sql = _psycopg().sql

    maint = maintenance(base)
    try:
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(scratch)))
        maint.execute(create.format(sql.Identifier(scratch)))
    finally:
        maint.close()
    _stand_state_stubs(base, scratch)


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
