from __future__ import annotations
import time
from gameright.core.found import Found
from .common import (
    _emit, _issue_rows, _layer_connect, _pr_row, _split_repo,
)
from .relay import _relay_dsn


#: The standing wait command (GR #2006): it hangs
#: on the layer's own wake — LISTEN first, read
#: second (the relay wait's order: subscribe, then
#: read, so a change landing between the two is
#: never missed) — and re-reads its predicate only
#: on a notice naming the waited table. The
#: channel is the read layer's own notify channel
#: (domainread.notify): its trigger fires on any
#: committed write to the notified tables, the
#: payload the changed table's name — the wake no
#: writer can bypass, where the write side's own
#: channel fires only from its writers' hands. No
#: polling stands in the path. The wait's outcome
#: rides its fields as ``exit_code`` in the
#: queue-wait discipline: 0 the predicate met, 2
#: the caller's bound reached unmet, 3 the ask
#: refused. Its read sibling stands in
#: commands/read.py.


class _Predicate:
    """One wait's predicate: what it waits on, the
    domain table whose notices wake its re-read
    (None — every notice — for the panel form,
    whose view reads across tables), its plain
    statement, and the read that judges it met."""

    def __init__(self, table, statement, judge, identity):
        self.table = table
        self.statement = statement
        self.judge = judge
        self.identity = identity


def _build_predicate(ctx, db):
    """The wait's predicate from its args, or a
    refusal Found. Building reads the layer once:
    a panel the layer does not hold refuses here;
    a pull request or issue row not yet standing
    does not — its row can land under the wait, and
    the notice that lands it wakes the re-read."""
    args = ctx.args
    repo = getattr(args, "repo", None)
    pr = getattr(args, "pr", None)
    issue = getattr(args, "issue", None)
    panel = getattr(args, "panel", None)
    named = [pr is not None, issue is not None, bool(panel)]
    if sum(named) != 1:
        return None, Found(
            lines=["refused: name exactly one wait: --pr N"
                   " (with --repo), --issue N, or --panel NAME"
                   " with --key, --field and --equals"],
            status="FAIL",
            fields={"ok": False, "exit_code": 3})
    if panel:
        key = getattr(args, "key", None)
        field = getattr(args, "field", None)
        equals = getattr(args, "equals", None)
        if key is None or not field or equals is None:
            return None, Found(
                lines=["refused: the panel wait names its row"
                       " and its fact: --key K --field F"
                       " --equals V"],
                status="FAIL",
                fields={"ok": False, "exit_code": 3})
        from ..domainread import read_panel
        from ..domainread.panels import PANELS
        from ..domainread.reads import _dict_rows

        try:
            read_panel(db, panel)
        except ValueError as error:
            return None, Found(
                lines=[f"refused: {error}"], status="FAIL",
                fields={"ok": False, "exit_code": 3})
        key_column, source = {
            name.removeprefix("presentation_"): (key_col, view)
            for name, view, key_col in PANELS
        }[panel]

        def judge(db):
            # The wait judges the panel's view — since
            # Step 6e (GR #2993) the panel IS its view,
            # live at every read: no prepared form stands
            # between the wait and the layer. (Before the
            # retirement the presentation was a
            # materialized refresh, and the wait judged
            # the source view so a refresh could not be
            # the only thing that woke it.)
            rows = _dict_rows(db, f"SELECT * FROM {source}")
            for row in rows:
                if str(row.get(key_column)) == str(key):
                    return str(row.get(field)) == str(equals)
            return False

        return _Predicate(
            None,
            f"the {panel} panel's row {key_column}={key}"
            f" standing with {field}={equals}",
            judge,
            {"panel": panel, "key": str(key),
             "field": field, "equals": str(equals)}), None
    pair = _split_repo(repo)
    if pr is not None:
        if pair is None:
            return None, Found(
                lines=["refused: --pr waits on one pull"
                       " request in one repo: name the repo"
                       " as OWNER/NAME in --repo"],
                status="FAIL",
                fields={"ok": False, "exit_code": 3})
        owner, name = pair
        ref = f"{owner}/{name}#{pr}"
        if getattr(args, "pr_ci", False):
            from ..domainread.verdict import pr_verdict

            def judge(db):
                verdict = pr_verdict(db, owner, name, pr)
                return verdict["state"] in ("green", "red")

            return _Predicate(
                "pull_requests",
                f"{ref}'s verdict settled (green or red)",
                judge,
                {"repo": f"{owner}/{name}", "number": pr,
                 "on": "verdict"}), None

        def judge(db):
            row = _pr_row(db, owner, name, pr)
            return row is not None and row["state"] == "merged"

        return _Predicate(
            "pull_requests", f"{ref} merged", judge,
            {"repo": f"{owner}/{name}", "number": pr,
             "on": "merged"}), None
    owner = name = None
    if pair is not None:
        owner, name = pair

    def judge(db):
        rows = _issue_rows(db, owner, name, issue)
        return len(rows) == 1 and rows[0]["state"] == "closed"

    where = f"{owner}/{name}" if pair else "the layer"
    return _Predicate(
        "issues", f"issue #{issue} in {where} closed", judge,
        {"number": issue, "on": "closed"}), None


def signal_wait_cmd(ctx) -> tuple[str, dict]:
    args = ctx.args
    db, refusal = _layer_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    try:
        predicate, refusal = _build_predicate(ctx, db)
        if refusal is not None:
            return _emit(ctx, refusal)
        import psycopg

        listen_db = psycopg.connect(_relay_dsn(ctx))
        try:
            listen_db.autocommit = True
            from ..domainread.notify import CHANNEL

            listen_db.execute(f"LISTEN {CHANNEL}")
            if predicate.judge(db):
                return _emit(ctx, Found(
                    lines=[f"RESULT met: {predicate.statement}"
                           " — it already stands"],
                    status="PASS",
                    fields={"ok": True, "met": True,
                            "exit_code": 0,
                            **predicate.identity}))
            timeout = getattr(args, "timeout", None)
            deadline = (None if timeout is None
                        else time.monotonic() + timeout)
            while True:
                wait = None
                if deadline is not None:
                    wait = deadline - time.monotonic()
                    if wait <= 0:
                        return _emit(ctx, Found(
                            lines=[f"RESULT not met at its"
                                   f" {timeout}s bound:"
                                   f" {predicate.statement}"],
                            status="INFO",
                            fields={"ok": True, "met": False,
                                    "waiting": True,
                                    "exit_code": 2,
                                    **predicate.identity}))
                for notice in listen_db.notifies(timeout=wait):
                    if (deadline is not None
                            and time.monotonic() >= deadline):
                        break
                    if (predicate.table is not None
                            and notice.payload
                            != predicate.table):
                        continue
                    if predicate.judge(db):
                        return _emit(ctx, Found(
                            lines=[f"RESULT met:"
                                   f" {predicate.statement}"],
                            status="PASS",
                            fields={"ok": True, "met": True,
                                    "exit_code": 0,
                                    **predicate.identity}))
        finally:
            listen_db.close()
    finally:
        db.close()
