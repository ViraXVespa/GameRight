from __future__ import annotations
import time
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_dsn


#: The standing read and wait commands (GR #2006):
#: the surface's own route onto the domain layer's
#: standing state, in the form the card's acceptance
#: sketch states. ``signal read`` answers one named
#: thing — a panel of the prepared state, one pull
#: request's standing row, one issue's standing
#: row — in one read, where a surface otherwise
#: polls the board or scrapes the page. ``signal
#: wait`` hangs on the layer's own wake: it LISTENs
#: first and reads second (the relay wait's order —
#: subscribe, then read, so a change landing
#: between the two is never missed), and re-reads
#: its predicate only on a notice naming the
#: waited table. The channel is the read layer's
#: own notify channel (domainread.notify): its
#: trigger fires on any committed write to the
#: notified tables, the payload the changed
#: table's name — the wake no writer can bypass,
#: where the write side's own channel fires only
#: from its writers' hands. No polling stands in
#: either path. The wait's outcome rides its
#: fields as ``exit_code`` in the queue-wait
#: discipline: 0 the predicate met, 2 the caller's
#: bound reached unmet, 3 the ask refused.


def _layer_connect(ctx):
    """Open the read/wait connection, in populate's
    DSN form (a deployment declaring the domain
    layer first, then --dsn, then the domain DSN's
    environment variable; the value is never
    printed), or the plain-words refusal the
    command answers with: (connection, None) or
    (None, Found)."""
    from ..domaininit import names_domain_database
    from ..setup import DSN_ENV

    dsn = _relay_dsn(ctx)
    if not dsn or not names_domain_database(dsn):
        return None, Found(
            lines=["the standing read stands on the domain "
                   "layer's PostgreSQL: name its DSN (--dsn, a "
                   "deployment declaring the domain layer, or "
                   f"the {DSN_ENV} environment variable)"],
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


def signal_read_cmd(ctx) -> tuple[str, dict]:
    args = ctx.args
    panel = getattr(args, "panel", None)
    repo = getattr(args, "repo", None)
    pr = getattr(args, "pr", None)
    issue = getattr(args, "issue", None)
    named = [bool(panel), pr is not None, issue is not None]
    if sum(named) != 1:
        return _refusal(
            ctx, "name exactly one thing to read: --panel NAME,"
            " --pr N (with --repo), or --issue N")
    pair = None
    if pr is not None or repo is not None:
        pair = _split_repo(repo)
        if pr is not None and pair is None:
            return _refusal(
                ctx, "--pr reads one pull request in one repo:"
                " name the repo as OWNER/NAME in --repo")
    db, refusal = _layer_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    try:
        if panel:
            return _read_panel(ctx, db, panel)
        if pr is not None:
            return _read_pr(ctx, db, pair, pr)
        return _read_issue(ctx, db, pair, issue)
    finally:
        db.close()


def _read_panel(ctx, db, panel):
    from ..domainread import read_panel

    try:
        rows = read_panel(db, panel)
    except ValueError as error:
        return _refusal(ctx, str(error))
    limit = getattr(ctx.args, "limit", None) or 100
    shown = rows[:limit]
    lines = [
        "\t".join(f"{key}={_stamp(value)}"
                  for key, value in row.items())
        for row in shown
    ]
    if len(rows) > len(shown):
        lines.append(
            f"… {len(rows) - len(shown)} more rows stand in"
            f" the panel; --limit raises the read's bound"
            f" (standing total {len(rows)})")
    if not lines:
        lines = [f"the {panel} panel stands empty"]
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={"ok": True, "panel": panel,
                "rows": len(rows), "shown": len(shown)}))


def _read_pr(ctx, db, pair, number):
    owner, name = pair
    ref = f"{owner}/{name}#{number}"
    row = _pr_row(db, owner, name, number)
    if row is None:
        return _emit(ctx, Found(
            lines=[f"no pull request row stands for {ref} in"
                   " the layer — populate is the cure where"
                   " the board carries it"],
            status="FAIL",
            fields={"ok": False, "repo": f"{owner}/{name}",
                    "number": number}))
    merged = row["state"] == "merged"
    lines = [
        f"{ref}: state {row['state']}"
        + (f", merged at {_stamp(row['merged_at'])}"
           if merged else
           f", opened at {_stamp(row['opened_at'])}"),
        f"title: {row['title']}",
    ]
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={"ok": True, "repo": f"{owner}/{name}",
                "number": number, "state": row["state"],
                "merged": merged,
                "merged_at": _stamp(row["merged_at"]),
                "opened_at": _stamp(row["opened_at"])}))


def _read_issue(ctx, db, pair, number):
    owner = name = None
    if pair is not None:
        owner, name = pair
    rows = _issue_rows(db, owner, name, number)
    if not rows:
        where = f"{owner}/{name}" if pair else "any repo"
        return _emit(ctx, Found(
            lines=[f"no issue row stands for #{number} in"
                   f" {where} in the layer — populate is the"
                   " cure where the board carries it"],
            status="FAIL",
            fields={"ok": False, "number": number}))
    if len(rows) > 1:
        repos = ", ".join(
            f"{row['repo_owner']}/{row['repo_name']}"
            for row in rows)
        return _refusal(
            ctx, f"issue #{number} stands in more than one"
            f" repo ({repos}) — name the one in --repo")
    row = rows[0]
    ref = f"{row['repo_owner']}/{row['repo_name']}#{number}"
    lines = [
        f"{ref}: state {row['state']}, opened at"
        f" {_stamp(row['opened_at'])}, closed at"
        f" {_stamp(row['closed_at'])}",
        f"title: {row['title']}",
    ]
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={"ok": True,
                "repo": f"{row['repo_owner']}/{row['repo_name']}",
                "number": number, "state": row["state"],
                "opened_at": _stamp(row["opened_at"]),
                "closed_at": _stamp(row["closed_at"])}))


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
            # The wait judges the panel's live source
            # view, not the prepared panel itself: the
            # presentation is a materialized refresh,
            # standing as of its last refresh, so a
            # wait judged on it could only be woken by
            # a refresh — the standing state the panel
            # prepares from is the wait's ground, and
            # it is live at every read.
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
