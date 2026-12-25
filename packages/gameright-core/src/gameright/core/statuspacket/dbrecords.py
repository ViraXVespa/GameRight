from __future__ import annotations
import json
import os
from pathlib import Path
from .watch import Watch


class DbReadError(Exception):
    """A db read that could not answer. The message is safe
    to print: it does not carry a connection string."""


# Tests replace this with a callable ``(deployment, repo) ->
# records``. The default reads the prepared views.
_db_reader = None


def _deployment_domain(deployment: str) -> tuple[str, str]:
    """(connection string, problem) for one signal deployment.

    The problem never includes the connection string. The
    pointer is the deployment's declared domain database
    (deployment.json's ``domain`` key, GR #1837): a
    deployment declaring no domain database names no home
    for this read, and a declared database that is not
    PostgreSQL is refused — the domain record stands on
    PostgreSQL."""
    path = Path(deployment).expanduser() / "deployment.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return "", f"{path} cannot be read as a signal deployment"
    domain = data.get("domain") if isinstance(data, dict) else None
    if not isinstance(domain, str) or not domain.strip():
        return "", (f"the deployment at {deployment} names no "
                    "domain database")
    try:
        from gameright.signal.journal import journal_backend_for
    except ImportError:
        return "", "the domain read layer is not installed"
    if journal_backend_for(domain.strip()) != "postgres":
        return "", (
            f"the deployment at {deployment} is not on PostgreSQL"
        )
    return domain.strip(), ""


def _load_db_records(watch: Watch, repo: str) -> dict:
    """The prepared-view records for one repo. A failure
    raises :class:`DbReadError`."""
    deployment = watch.db_deployment or os.environ.get(
        "GAMERIGHT_SIGNAL_DEPLOYMENT", ""
    )
    if _db_reader is not None:
        try:
            loaded = _db_reader(deployment, repo)
        except DbReadError:
            raise
        except Exception:
            raise DbReadError(
                f"db read for {repo}: the domain read did not answer"
            ) from None
        if not isinstance(loaded, dict):
            raise DbReadError(
                f"db read for {repo}: the domain read did not "
                "answer with records"
            )
        return loaded
    dsn = ""
    if deployment:
        dsn, problem = _deployment_domain(deployment)
        if problem:
            raise DbReadError(f"db read for {repo}: {problem}")
    else:
        dsn = os.environ.get("GAMERIGHT_DOMAIN_DSN", "")
    if not dsn:
        raise DbReadError(
            f"db read for {repo}: no signal deployment is "
            "configured (db.deployment in design/status.yaml, "
            "or GAMERIGHT_SIGNAL_DEPLOYMENT)"
        )
    try:
        from gameright.signal.statusread import (
            StatusReadError, read_repo,
        )
    except ImportError:
        raise DbReadError(
            f"db read for {repo}: the domain read layer is not "
            "installed"
        ) from None
    try:
        loaded = read_repo(dsn, repo)
    except StatusReadError as exc:
        raise DbReadError(str(exc)) from None
    return loaded


def _db_moment_problem(repo: str, issues: list, prs: list) -> str:
    """A named refusal when a row the window must classify
    carries no moment. An open count alone is not a window."""
    for row in issues:
        number = row.get("number")
        if not row.get("opened_at"):
            return (
                f"db read for {repo}: issue {number} carries no "
                "opened_at in standing_status_issues, so the "
                "window cannot be counted"
            )
        if str(row.get("state") or "").lower() == "closed" and not row.get(
            "closed_at"
        ):
            return (
                f"db read for {repo}: issue {number} is closed and "
                "standing_status_issues carries no closed_at, so "
                "the window cannot be counted"
            )
    for row in prs:
        number = row.get("number")
        if not row.get("opened_at"):
            return (
                f"db read for {repo}: pull request {number} carries "
                "no opened_at in standing_status_pull_requests, so "
                "the window cannot be counted"
            )
        if str(row.get("state") or "").lower() == "merged" and not row.get(
            "merged_at"
        ):
            return (
                f"db read for {repo}: pull request {number} is merged "
                "and standing_status_pull_requests carries no "
                "merged_at, so the window cannot be counted"
            )
    return ""
