from __future__ import annotations
import json
from pathlib import Path
from .. import watch, watchverdict
from .main import RESIDUAL_CARRIED, RESIDUAL_CLEARED, main_fact, main_standing, note_main
from .residuals import note_residuals, pr_standing, queue_order, residuals_item


def _read_json(path: Path) -> tuple[dict | None, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"the read at {path} cannot be read ({exc})"
    if not isinstance(data, dict):
        return None, f"the read at {path} is not a read (no object at its head)"
    return data, ""


def queue(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch queue``: judge
    the saved reads in --reads (one check-runs read
    per registered PR, named pr-<N>-check-runs.json,
    an optional saved PR read beside it as
    pr-<N>-read.json — the Actions form's names) and
    the base branch's read (--main-read), state
    the landing order over the repo's registered
    PRs, attribute their reds against the base
    branch's settled standing, and carry red-on-main
    runs onto the standing residuals item. Writes
    the watch state (--state) and the sink (--sink)."""
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    if not repo or "/" not in repo:
        return watch._refusal(
            ctx,
            ["watch queue: the queue commands name a repo as OWNER/REPO (--repo). Nothing was written."],
            "bad-registration",
        )
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return watch._refusal(ctx, [f"watch queue: {problem} Nothing was written."], "bad-state")
    entries = [e for e in state["registrations"] if e["repo"] == repo]
    if not entries:
        ctx.out.line(
            f"watch queue: no PRs are registered for {repo} — no landing stands in its queue."
        )
        return "INFO", {"repo": repo, "registered": 0, "ready": 0, "next": 0, "residuals": 0}
    reads_arg = str(getattr(ctx.args, "reads", "") or "")
    reads = Path(reads_arg).expanduser() if reads_arg else None
    destination = str(getattr(ctx.args, "destination", "") or "").strip() or entries[0]["destination"]
    events: list[dict] = []

    main = main_fact(state, repo)
    main_fresh = False
    main_arg = str(getattr(ctx.args, "main_read", "") or "")
    if main_arg:
        payload, problem = _read_json(Path(main_arg).expanduser())
        if problem:
            return watch._refusal(ctx, [f"watch queue: {problem} Nothing was written."], "bad-read")
        standing = main_standing(payload)
        if standing["settled"]:
            note_main(state, repo, standing)
            events.extend(note_residuals(state, repo, standing, "queue", None, destination))
            main = main_fact(state, repo)
            main_fresh = True

    standings = []
    for entry in entries:
        pr = int(entry["pr"])
        payload = None
        pr_read = None
        read_problem = ""
        if reads is not None:
            payload, read_problem = _read_json(reads / f"pr-{pr}-check-runs.json")
            pr_path = reads / f"pr-{pr}-read.json"
            if pr_path.is_file():
                pr_read, pr_problem = _read_json(pr_path)
                if pr_problem:
                    pr_read = None
                    read_problem = read_problem or pr_problem
        row = pr_standing(state, entry, payload, pr_read, main)
        if payload is None and read_problem:
            row["problem"] = read_problem
        standings.append(row)
        if payload is not None:
            events.extend(
                watchverdict.apply_check_runs(state, repo, pr, payload, pr_read=pr_read)
            )
    order = queue_order(standings)
    item = residuals_item(state, repo)

    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)

    if main is None:
        main_line = (
            "main: no settled read of the base branch stands — reds stand "
            "unattributed until one is judged (--main-read)"
        )
    else:
        fresh = "read this run" if main_fresh else "on record"
        if main["verdict"] == "green":
            main_line = f"main: green at {main['sha']} ({fresh})"
        else:
            names = ", ".join(fact.get("name", "") for fact in main["failing"]) or "unnamed checks"
            main_line = (
                f"main: red at {main['sha']} ({fresh}) — failing: {names}; "
                "its reds stand on the residuals item, and no landing is taxed for them"
            )
    ctx.out.line(f"landing queue for {repo} — {main_line}.")
    if item["runs"]:
        carried = "; ".join(
            f"{row['name']} (since {row['since_sha']})" for row in item["runs"]
        )
        ctx.out.line(
            f"residuals item: {len(item['runs'])} carried red(s) standing — {carried}."
        )
    else:
        ctx.out.line("residuals item: nothing carried.")
    for row in standings:
        ctx.out.line(_standing_line(row, order))
    if order["next"]:
        ctx.out.line(
            f"next landing: #{order['next']} — land it, then re-read the queue: "
            "every standing behind it was earned against the base it moves."
        )
    else:
        ctx.out.line("next landing: none stands ready.")
    fields = {
        "repo": repo,
        "registered": len(entries),
        "ready": len(order["ready"]),
        "next": order["next"],
        "residuals": len(item["runs"]),
        "events": len(events),
    }
    carried_now = [e for e in events if e.get("transition") == RESIDUAL_CARRIED]
    cleared_now = [e for e in events if e.get("transition") == RESIDUAL_CLEARED]
    if carried_now:
        fields["carried"] = len(carried_now)
    if cleared_now:
        fields["cleared"] = len(cleared_now)
    if main is not None:
        fields["main"] = main["verdict"]
    return "PASS", fields


def _standing_line(row: dict, order: dict) -> str:
    pr = row["pr"]
    standing = row["standing"]
    if standing == "ready":
        if pr == order["next"]:
            return f"#{pr}: ready — settled green, mergeable clean; the queue's next landing."
        return (
            f"#{pr}: ready — settled green, mergeable clean; standing behind "
            f"#{order['next']}, its standing provisional until that landing lands."
        )
    if standing == "held":
        return (
            f"#{pr}: held — settled green, standing conflicting: main moved; "
            "its remedy is the reconcile act, and it blocks nothing behind it."
        )
    if standing == "waiting":
        return f"#{pr}: waiting — its checks have not settled at {row['sha'] or 'its read head'}."
    if standing == "red":
        names = ", ".join(fact.get("name", "") for fact in row["failing"]) or "unnamed checks"
        line = f"#{pr}: red — failing: {names}."
        if row["carried"] and not row["own"]:
            carried = ", ".join(fact.get("name", "") for fact in row["carried"])
            line += (
                f" Every failing run is red on main too ({carried}) — the red is "
                "carried to the residuals item, not taxed to this PR."
            )
        elif row["carried"]:
            own = ", ".join(fact.get("name", "") for fact in row["own"])
            carried = ", ".join(fact.get("name", "") for fact in row["carried"])
            line += f" Its own: {own}. Red on main too, carried: {carried}."
        return line
    if standing == "unverified":
        return (
            f"#{pr}: unverified — settled green, but its mergeable state stands "
            "unread, so it cannot be stated ready."
        )
    problem = f" ({row['problem']})" if row["problem"] else ""
    return f"#{pr}: unknown — no standing can be stated{problem}."
