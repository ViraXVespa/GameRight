from __future__ import annotations
from gameright.core.found import Found
from ..setup import (
    SETUP_STEPS, guided_root, load_deployment, run_setup,
)
from .common import _emit


def _relay_dsn(ctx) -> str:
    """The relay commands' DSN resolution, in populate's
    form first: a deployment declaring the domain layer
    names its declared database, then --dsn, then the
    domain DSN's environment variable — and where none
    of those names one, the discovery (GR #3076): the
    deployment's env file sought in the deployment's
    standing places, in GR #3038's form for the design
    route, so the route runs bare on a machine where
    the deployment stands. The discovery fills an
    absence; it never overrides a presence. The value
    is never printed."""
    import os

    from ..setup import DSN_ENV, discovered_dsn

    deployment = getattr(ctx.args, "deployment", None)
    dsn = getattr(ctx.args, "dsn", None) or ""
    if deployment and not dsn:
        config = load_deployment(deployment)
        if config.get("domain_init"):
            dsn = str(config.get("domain", ""))
    if not dsn:
        dsn = os.environ.get(DSN_ENV, "")
    if not dsn:
        dsn = discovered_dsn(os.environ, deployment)
    return dsn


def _relay_connect(ctx):
    """Open the relay's acting connection, or the
    plain-words refusal the command answers with:
    (connection, None) or (None, Found)."""
    from ..domaininit import names_domain_database
    from ..setup import DSN_ENV

    dsn = _relay_dsn(ctx)
    if not dsn or not names_domain_database(dsn):
        return None, Found(
            lines=["the relay stands on the domain layer's "
                   "PostgreSQL: name its DSN (--dsn, a deployment "
                   "declaring the domain layer, the "
                   f"{DSN_ENV} environment variable, or the "
                   "deployment's env file in its standing "
                   "places)"],
            status="FAIL", fields={"ok": False})
    try:
        import psycopg
    except ImportError:
        return None, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False})
    return psycopg.connect(dsn), None


def relay_ask_cmd(ctx) -> tuple[str, dict]:
    """The relay's ask (issue #1821): one call — the
    entry written and the worker flagged in one
    transaction, then the wait as the call's second
    half, the answer printed as the call's own return.
    The wait is re-enterable: --relay-id (or the
    standing flag) re-attaches, --no-wait returns with
    the entry standing, and a --timeout cut leaves the
    entry and the flag exactly as they stood."""
    from ..domainrelay import (
        RelayRefusal, RelayTimeout, RelayWriter, settle_answered,
        wait_for_answer,
    )

    worker = str(getattr(ctx.args, "worker", "") or "")
    target = str(getattr(ctx.args, "target", "") or "")
    message = str(getattr(ctx.args, "message", "") or "")
    relay_id = getattr(ctx.args, "relay_id", None)
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    writer = RelayWriter(db)
    try:
        entry = writer.ask(worker, target, message,
                           relay_id=relay_id)
    except RelayRefusal as refused:
        db.close()
        return _emit(ctx, Found(
            lines=[str(refused)], status="FAIL",
            fields={"ok": False}))
    if not entry.open:
        # A re-attach onto an answered entry: the answer
        # returns at once, and the resume's flag-clear
        # lands in the same act — the settle the wait's
        # own wake performs.
        settled = settle_answered(writer, worker, entry)
        db.close()
        return _emit(ctx, Found(
            lines=[str(settled.answer)], status="PASS",
            fields={"ok": True, "relay_id": settled.id,
                    "answered_by": settled.answered_by_name}))
    if bool(getattr(ctx.args, "no_wait", False)):
        db.close()
        return _emit(ctx, Found(
            lines=[f"relay entry {entry.id} stands open — "
                   f"{worker} stands parked, flagged "
                   "direction_requested; the wait re-enters "
                   "by re-firing the ask"],
            status="PASS",
            fields={"ok": True, "relay_id": entry.id,
                    "parked": True}))
    import psycopg

    listen_db = psycopg.connect(_relay_dsn(ctx))
    try:
        answered = wait_for_answer(
            listen_db, db, entry.id, worker,
            timeout=getattr(ctx.args, "timeout", None))
    except RelayTimeout as cut:
        return _emit(ctx, Found(
            lines=[str(cut)], status="INFO",
            fields={"ok": True, "relay_id": entry.id,
                    "waiting": True}))
    except RelayRefusal as refused:
        return _emit(ctx, Found(
            lines=[str(refused)], status="FAIL",
            fields={"ok": False, "relay_id": entry.id}))
    finally:
        listen_db.close()
        db.close()
    return _emit(ctx, Found(
        lines=[str(answered.answer)], status="PASS",
        fields={"ok": True, "relay_id": answered.id,
                "answered_by": answered.answered_by_name}))


def relay_answer_cmd(ctx) -> tuple[str, dict]:
    """The relay's desk side (issue #1821): the answer
    written to the entry's own row — or, under --close,
    the desk's closing words standing as the answer.
    The write's notice is the waiter's wake."""
    from ..domainrelay import RelayRefusal, RelayWriter

    worker = str(getattr(ctx.args, "worker", "") or "")
    entry_id = int(getattr(ctx.args, "entry", 0) or 0)
    answer = str(getattr(ctx.args, "answer", "") or "")
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    writer = RelayWriter(db)
    try:
        if bool(getattr(ctx.args, "close", False)):
            entry = writer.close(entry_id, worker, answer)
            verb = "closed"
        else:
            entry = writer.answer(entry_id, worker, answer)
            verb = "answered"
    except RelayRefusal as refused:
        return _emit(ctx, Found(
            lines=[str(refused)], status="FAIL",
            fields={"ok": False}))
    finally:
        db.close()
    return _emit(ctx, Found(
        lines=[f"relay entry {entry.id} {verb} by {worker} — "
               "the waiter wakes on the write"],
        status="PASS",
        fields={"ok": True, "relay_id": entry.id,
                "answered_by": entry.answered_by_name}))


def _record_connect(ctx):
    """Open the assignment record's read connection, in
    the relay's DSN form (a deployment declaring the
    domain layer first, then --dsn, then the domain
    DSN's environment variable, then the discovery in
    the deployment's standing places; the value is
    never printed), or the plain-words refusal the
    command answers with: (connection, None) or
    (None, Found)."""
    from ..domaininit import names_domain_database
    from ..setup import DSN_ENV

    dsn = _relay_dsn(ctx)
    if not dsn or not names_domain_database(dsn):
        return None, Found(
            lines=["the assignment record stands on the domain "
                   "layer's PostgreSQL: name its DSN (--dsn, a "
                   "deployment declaring the domain layer, the "
                   f"{DSN_ENV} environment variable, or the "
                   "deployment's env file in its standing "
                   "places)"],
            status="FAIL", fields={"ok": False})
    try:
        import psycopg
    except ImportError:
        return None, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False})
    return psycopg.connect(dsn), None


def assignment_record_cmd(ctx) -> tuple[str, dict]:
    """The assignment record's read (GR #1187, slice
    S1): the refill outcomes and the shadow record
    together — the would-be assignments the shadow
    computed, the gradings they stand under, and the
    seatings the loop actually took, read off the
    domain layer's tables. Read-class: the command
    writes nothing, and its MCP op is classified read
    with it (GR #1191's gap 3)."""
    from ..domainshadow import read_record

    desk = str(getattr(ctx.args, "desk", "") or "") or None
    limit = int(getattr(ctx.args, "limit", 50) or 50)
    db, refusal = _record_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        record = read_record(db, desk=desk, limit=limit)
    finally:
        db.close()
    lines: list[str] = []
    for row in record["shadow"]:
        pick = row["pick"]
        if pick is not None:
            members = ", ".join(
                f"issue {member['issue_id']}"
                f" (tree {member['worktree_name']})"
                for member in pick.get("members", ()))
            head = (f"shadow {row['id']} [{row['experiment']}] "
                    f"{row['desk']}: would seat grouping issue "
                    f"{row['grouping_issue_id']} — {members}")
        else:
            head = (f"shadow {row['id']} [{row['experiment']}] "
                    f"{row['desk']}: stood on the leg {row['leg']}")
            if row["member_issue_id"] is not None:
                head += f" (member issue {row['member_issue_id']})"
        lines.append(head)
        if row["grade"] is not None:
            lines.append(
                f"  graded {row['grade']}: {row['grade_detail']}")
        else:
            lines.append("  ungraded — no seating stands against it yet")
    for row in record["outcomes"]:
        lines.append(
            f"{row['kind']} [{row['desk']}]: {row['summary']}")
    if not lines:
        lines.append("the assignment record stands empty")
    fields = {
        "ok": True,
        "shadow_rows": len(record["shadow"]),
        "outcomes": len(record["outcomes"]),
        "ungraded": sum(
            1 for row in record["shadow"] if row["grade"] is None),
    }
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))
