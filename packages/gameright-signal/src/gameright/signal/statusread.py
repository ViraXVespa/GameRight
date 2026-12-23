"""The status packet's database read (GR #1845).

One repo's window records, drawn from the domain read
layer's prepared views on PostgreSQL:

- ``standing_status_issues`` — number, title, state,
  opened_at, closed_at, body
- ``standing_status_pull_requests`` — the same for pull
  requests, plus merged_at and the file list
- ``standing_status_documents`` — the design documents
  the roadmap derivation and the door counts read

The connection string is the caller's. This module never
prints it. A view that does not answer raises
:class:`StatusReadError` with a fixed sentence: the
database's own error text is not repeated, because a
connection failure can carry the string that opened it.
"""

from __future__ import annotations

from datetime import datetime, timezone


class StatusReadError(Exception):
    """The prepared views did not answer. The message is
    safe to print: it does not carry a connection string."""


def _iso(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
    text = str(value).strip()
    return text or None


def _row(record: dict, keys: tuple[str, ...]) -> dict:
    out = {}
    for key in keys:
        value = record.get(key)
        if key in {"opened_at", "closed_at", "merged_at", "read_at"}:
            out[key] = _iso(value)
        elif key == "files":
            out[key] = [str(item) for item in (value or [])]
        elif key == "number":
            out[key] = int(value)
        else:
            out[key] = "" if value is None else value
    return out


def read_repo(dsn: str, repo: str) -> dict:
    """One repo's status records from the prepared views.

    ``repo`` is ``owner/name``. The result carries
    ``database`` (PostgreSQL's ``current_database()``) and
    ``read_at`` (the database clock), plus ``issues``,
    ``prs``, and ``documents``. A failure raises
    :class:`StatusReadError` and does not include the
    connection string.
    """
    owner, _, name = str(repo).partition("/")
    if not owner or not name or "/" in name:
        raise StatusReadError(
            f"db read for {repo}: a repository is owner/name"
        )
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:
        raise StatusReadError(
            "db read: psycopg is not installed — the domain "
            "read stands on PostgreSQL"
        ) from exc
    try:
        db = psycopg.connect(dsn, row_factory=dict_row)
    except Exception:
        raise StatusReadError(
            f"db read for {repo}: the PostgreSQL domain "
            "database did not open"
        ) from None
    try:
        try:
            info = db.execute(
                "SELECT current_database() AS database, "
                "clock_timestamp() AS read_at"
            ).fetchone()
            issues = db.execute(
                "SELECT number, title, state, opened_at, "
                "closed_at, body FROM standing_status_issues "
                "WHERE repo_owner = %s AND repo_name = %s "
                "ORDER BY number",
                (owner, name),
            ).fetchall()
            prs = db.execute(
                "SELECT number, title, state, opened_at, "
                "merged_at, files FROM standing_status_pull_requests "
                "WHERE repo_owner = %s AND repo_name = %s "
                "ORDER BY number",
                (owner, name),
            ).fetchall()
            documents = db.execute(
                "SELECT path, body, sha, read_at "
                "FROM standing_status_documents "
                "WHERE repo_owner = %s AND repo_name = %s "
                "ORDER BY path",
                (owner, name),
            ).fetchall()
        except Exception:
            raise StatusReadError(
                f"db read for {repo}: the prepared views "
                "standing_status_issues, "
                "standing_status_pull_requests, and "
                "standing_status_documents did not answer"
            ) from None
    finally:
        db.close()
    if not isinstance(info, dict):
        raise StatusReadError(
            f"db read for {repo}: the domain database did not "
            "name itself"
        )
    return {
        "database": str(info.get("database") or ""),
        "read_at": _iso(info.get("read_at")) or "",
        "issues": [
            _row(row, (
                "number", "title", "state", "opened_at",
                "closed_at", "body",
            ))
            for row in issues
        ],
        "prs": [
            _row(row, (
                "number", "title", "state", "opened_at",
                "merged_at", "files",
            ))
            for row in prs
        ],
        "documents": [
            _row(row, ("path", "body", "sha", "read_at"))
            for row in documents
        ],
    }
