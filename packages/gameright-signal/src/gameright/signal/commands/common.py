from __future__ import annotations
from gameright.core.found import Found


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _split(value: str | None) -> list[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def _layer_connect(ctx):
    """Open the read/wait connection, in the relay's
    DSN form (a deployment declaring the domain
    layer first, then --dsn, then the domain DSN's
    environment variable, then the discovery in the
    deployment's standing places; the value is never
    printed), or the plain-words refusal the
    command answers with: (connection, None) or
    (None, Found)."""
    from ..domaininit import names_domain_database
    from ..setup import DSN_ENV

    from .relay import _relay_dsn

    dsn = _relay_dsn(ctx)
    if not dsn or not names_domain_database(dsn):
        return None, Found(
            lines=["the standing read stands on the domain "
                   "layer's PostgreSQL: name its DSN (--dsn, a "
                   "deployment declaring the domain layer, "
                   f"the {DSN_ENV} environment variable, or "
                   "the deployment's env file in its standing "
                   "places)"],
            status="FAIL",
            fields={"ok": False, "exit_code": 3})
    try:
        import psycopg
    except ImportError:
        return None, Found(
            lines=["psycopg is not installed — the postgres "
                   "extra is the cure "
                   "(gameright-signal[postgres])"],
            status="FAIL",
            fields={"ok": False, "exit_code": 3})
    return psycopg.connect(dsn), None


def _refusal(ctx, line: str):
    return _emit(ctx, Found(
        lines=[f"refused: {line}"], status="FAIL",
        fields={"ok": False, "exit_code": 3}))


def _split_repo(value):
    parts = (value or "").split("/")
    if len(parts) != 2 or not all(parts):
        return None
    return parts[0], parts[1]


def _stamp(value) -> str:
    return "never" if value is None else str(value)


def _pr_row(db, owner, name, number):
    from ..domainread.reads import _dict_rows

    rows = _dict_rows(
        db,
        "SELECT * FROM standing_status_pull_requests"
        " WHERE repo_owner = %s AND repo_name = %s"
        " AND number = %s",
        (owner, name, number),
    )
    return rows[0] if rows else None


def _issue_rows(db, owner, name, number):
    from ..domainread.reads import _dict_rows

    if owner is None:
        return _dict_rows(
            db,
            "SELECT * FROM standing_status_issues"
            " WHERE number = %s",
            (number,),
        )
    return _dict_rows(
        db,
        "SELECT * FROM standing_status_issues"
        " WHERE repo_owner = %s AND repo_name = %s"
        " AND number = %s",
        (owner, name, number),
    )
