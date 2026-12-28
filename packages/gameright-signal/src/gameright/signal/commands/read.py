from __future__ import annotations
from gameright.core.found import Found
from .common import (
    _emit, _issue_rows, _layer_connect, _pr_row, _refusal,
    _split_repo, _stamp,
)


#: The standing read command (GR #2006): the
#: surface's own route onto the domain layer's
#: standing state. ``signal read`` answers one
#: named thing — a panel of the prepared state,
#: one pull request's standing row, one issue's
#: standing row — in one read, where a surface
#: otherwise polls the board or scrapes the page.
#: Its wait sibling stands in commands/wait.py;
#: the pair share their connection and row reads
#: through commands/common.py.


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
