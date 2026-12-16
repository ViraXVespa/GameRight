"""The landing queue (issue #745): the watcher's
ordering half, and the attribution of reds before
they are taxed.

The watcher of the #654 family already reconciles:
a settled-green PR that main has moved under is
repaired by the system, and flags fire only for
valid issues. What it never denominated is the
order landings are taken in, and whose a red is.
Desks landing several ready PRs took them in
whatever order they were noticed, and a red that
main already carried was taxed to every landing
that met it — the shape ADE's land stage answers
with its standing residuals card (prior art, MIT;
docs/credits.md), carried there on one machine's
local trunk, with a trunk reset as its cure.

The shape here is fitted to how this house lands —
through GitHub PRs under branch protection, where
a reset of the shared trunk is a force-push and is
not ours to perform:

- **The queue.** Landings that stand ready are
  taken one at a time in a denominated order — the
  order their watches stand registered. Exactly one
  landing is named next; every other ready standing
  is provisional, re-read after the landing ahead
  of it lands, because a landing moves the base
  every later standing was earned against. A PR
  that is not ready is named with its standing and
  its remedy, and blocks nothing: the queue
  proceeds past it to the next ready landing.
- **Attribution before tax.** A red is attributed
  before it is taxed: a failing run that also
  fails on the base branch's own settled head is
  red on main too, and is carried to the repo's
  one standing residuals item instead of being
  taxed to the PR or the landing that met it. A
  red whose failing runs all carry stands
  attributed, not owned. The residuals item is a
  record in the watch state: runs arrive with the
  head they were first seen failing at, and clear
  when a later settled read of main no longer
  fails them — the fix landed forward, which is
  the honest equivalent of ADE's reset: the
  landing is named, the residual is filed, the
  fix lands forward.
- **Reads, judged fresh.** Like the reconciler,
  the queue judges saved reads — one check-runs
  read per registered PR, an optional saved PR
  read beside it, and a read of the base branch's
  head — through the same verdict core, so a
  verdict means the same thing whichever door
  judged it. The settled events a read fires are
  the watcher's own, deduped as everywhere; the
  queue adds its denominations beside them.

The core below is pure over the state and the
reads; the handler is the thin door. Nothing here
merges, pushes or lands: the queue denominates
the order and the attribution, and the desk (or
the reconcile act, for the held case) does the
landing."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from . import watch, watchverdict

RESIDUAL_CARRIED = "residual-carried"
RESIDUAL_CARRIED_TITLE = "residual carried: red on main too"
RESIDUAL_CARRIED_REMEDY = (
    "the red stands on the repo's one standing residuals "
    "item; no landing is taxed for it — the fix lands "
    "forward as its own change"
)
RESIDUAL_CLEARED = "residual-cleared"
RESIDUAL_CLEARED_TITLE = "residual cleared: the fix landed forward"


def _iso(now: datetime | None) -> str:
    moment = now if now is not None else datetime.now(timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _groups(payload: dict) -> dict[str, list[dict]]:
    """One check-runs read's runs grouped by head
    sha, in the reconciler's fact shape."""
    groups: dict[str, list[dict]] = {}
    for run in payload.get("check_runs") or []:
        fact = {k: run.get(k) or "" for k in ("name", "status", "started_at")}
        fact["conclusion"] = run.get("conclusion")
        groups.setdefault(run.get("head_sha") or "", []).append(fact)
    return groups


def main_standing(payload: dict) -> dict:
    """The base branch's standing from one check-runs
    read assembled for its current head: the settled
    judgement over the head's runs. A read carrying
    several heads is judged at the head whose runs
    started latest (the newest head the read knows);
    a tie goes to the larger group, then to the
    later sha, so the choice never depends on file
    order. An unsettled or empty read settles
    nothing: its standing says so, and no fact is
    taken from it."""
    groups = _groups(payload)
    groups.pop("", None)
    if not groups:
        return {"sha": "", "settled": False, "verdict": None, "failing": [], "runs": 0}

    def key(item):
        sha, runs = item
        latest = max((run.get("started_at") or "") for run in runs)
        return (latest, len(runs), sha)

    sha, runs = max(groups.items(), key=key)
    verdict = watchverdict.verdict_for_runs(runs)
    return {
        "sha": sha,
        "settled": verdict["settled"],
        "verdict": verdict["verdict"],
        "failing": verdict["failing"],
        "runs": len(runs),
    }


def note_main(state: dict, repo: str, standing: dict, now=None) -> None:
    """Record one settled main standing for a repo.
    Only a settled read is recorded: an unsettled
    read is an absence of knowledge and never
    overwrites the standing fact, exactly as an
    unreadable mergeable state never does."""
    if not standing.get("settled"):
        return
    state.setdefault("main", {})[repo] = {
        "sha": standing["sha"],
        "verdict": standing["verdict"],
        "failing": standing["failing"],
        "at": _iso(now),
    }


def main_fact(state: dict, repo: str) -> dict | None:
    """The recorded settled standing of a repo's
    base branch, or None when no settled read of it
    stands — attribution then cannot run, and the
    queue says so rather than guessing."""
    fact = (state.get("main") or {}).get(repo)
    return fact if isinstance(fact, dict) and fact.get("sha") else None


def attribute(failing: list, main_failing: list) -> tuple[list, list]:
    """(own, carried): one red's failing runs split
    by attribution. A run whose name also fails on
    the base branch's settled head is red on main
    too and carries; the rest are the red's own.
    Attribution is by run name — the same check,
    red in both places — never by conclusion, which
    is the run's own business in each place."""
    on_main = {fact.get("name") for fact in main_failing if isinstance(fact, dict)}
    own, carried = [], []
    for fact in failing:
        (carried if fact.get("name") in on_main else own).append(fact)
    return own, carried


def residuals_item(state: dict, repo: str) -> dict:
    """The repo's one standing residuals item: the
    record carried reds stand on. Created empty on
    first touch; its runs are {name, conclusion,
    since_sha, first_at, last_at} in the order they
    were carried."""
    item = state.setdefault("residuals", {}).setdefault(
        repo, {"runs": [], "updated_at": ""}
    )
    if not isinstance(item.get("runs"), list):
        item["runs"] = []
    return item


def _residual_event(state, repo, sha, transition, title, run, source, now, destination, remedy=""):
    key = f"{repo}|main|{sha}|{transition}:{run}"
    if key in state["fired"]:
        return None
    state["fired"].append(key)
    record = {
        "kind": watchverdict.EVENT_KIND,
        "version": watchverdict.EVENT_VERSION,
        "repo": repo,
        "pr": 0,
        "head_sha": sha,
        "verdict": "",
        "mergeable": "unknown",
        "transition": transition,
        "title": title,
        "run": run,
        "destination": destination,
        "source": source,
        "fired_at": _iso(now),
    }
    if remedy:
        record["remedy"] = remedy
    return record


def note_residuals(state: dict, repo: str, standing: dict, source: str, now, destination: str) -> list[dict]:
    """Fold one settled main standing into the
    repo's residuals item and return the transition
    records it fires. A failing run not standing on
    the item is carried onto it (residual-carried);
    a run standing on the item that a settled read
    no longer fails has cleared (residual-cleared —
    the fix landed forward). An unsettled standing
    folds nothing: what main carries is not known
    from a read that has not settled."""
    if not standing.get("settled"):
        return []
    item = residuals_item(state, repo)
    sha = standing["sha"]
    failing = {fact.get("name"): fact for fact in standing["failing"]}
    events = []
    standing_names = {row["name"] for row in item["runs"]}
    for name, fact in failing.items():
        if name in standing_names:
            for row in item["runs"]:
                if row["name"] == name:
                    row["conclusion"] = fact.get("conclusion")
                    row["last_at"] = _iso(now)
            continue
        item["runs"].append(
            {
                "name": name,
                "conclusion": fact.get("conclusion"),
                "since_sha": sha,
                "first_at": _iso(now),
                "last_at": _iso(now),
            }
        )
        event = _residual_event(
            state, repo, sha, RESIDUAL_CARRIED, RESIDUAL_CARRIED_TITLE,
            name, source, now, destination, RESIDUAL_CARRIED_REMEDY,
        )
        if event is not None:
            events.append(event)
    kept = []
    for row in item["runs"]:
        if row["name"] in failing:
            kept.append(row)
            continue
        event = _residual_event(
            state, repo, sha, RESIDUAL_CLEARED, RESIDUAL_CLEARED_TITLE,
            row["name"], source, now, destination,
        )
        if event is not None:
            events.append(event)
    item["runs"] = kept
    item["updated_at"] = _iso(now)
    return events


def pr_standing(state: dict, entry: dict, payload: dict | None, pr_read: dict | None, main: dict | None) -> dict:
    """One registered PR's standing for the queue,
    judged from its saved reads: {standing, sha,
    verdict, failing, own, carried, mergeable,
    problem}. The standing classes: ready (settled
    green, mergeable clean), held (settled green,
    standing conflicting — the reconcile act is its
    remedy), waiting (its checks have not settled),
    red (settled red; own and carried name its
    attribution when a settled main fact stands),
    unverified (settled green, mergeable unread —
    green a desk cannot yet denominate mergeable),
    unknown (no read stands, or the read cannot
    name the PR's standing head)."""
    repo, pr = entry["repo"], int(entry["pr"])
    base = {
        "pr": pr, "standing": "unknown", "sha": "", "verdict": None,
        "failing": [], "own": [], "carried": [], "mergeable": "unknown",
        "problem": "",
    }
    if payload is None:
        base["problem"] = "no check-runs read stands for it in the reads"
        return base
    groups = _groups(payload)
    groups.pop("", None)
    head = ""
    if isinstance(pr_read, dict):
        pr_obj = pr_read.get("pull_request")
        if not isinstance(pr_obj, dict):
            pr_obj = pr_read
        head = ((pr_obj.get("head") or {}).get("sha")) or ""
    if head and head not in groups:
        base["sha"] = head
        base["problem"] = "the check-runs read carries no runs for the PR's standing head"
        return base
    if not head:
        if len(groups) == 1:
            head = next(iter(groups))
        elif not groups:
            base["problem"] = "the check-runs read carries no runs"
            return base
        else:
            base["problem"] = "the check-runs read carries several heads and no PR read names the standing one"
            return base
    base["sha"] = head
    verdict = watchverdict.verdict_for_runs(groups[head])
    if not verdict["settled"]:
        base["standing"] = "waiting"
        return base
    base["verdict"] = verdict["verdict"]
    base["failing"] = verdict["failing"]
    if isinstance(pr_read, dict):
        pr_obj = pr_read.get("pull_request")
        if not isinstance(pr_obj, dict):
            pr_obj = pr_read
        base["mergeable"] = watchverdict.mergeable_from_pr(pr_obj)
    else:
        base["mergeable"] = watchverdict.mergeable_for(state, repo, pr, head)
    if verdict["verdict"] == "red":
        base["standing"] = "red"
        if main is not None:
            base["own"], base["carried"] = attribute(verdict["failing"], main.get("failing") or [])
        return base
    if base["mergeable"] == "clean":
        base["standing"] = "ready"
    elif base["mergeable"] == "conflicting":
        base["standing"] = "held"
    else:
        base["standing"] = "unverified"
    return base


def queue_order(standings: list[dict]) -> dict:
    """The denominated order over one repo's
    standings, in registration order (the order the
    standings stand in the list): the ready landings
    in that order, exactly one named next, the rest
    ready-but-behind — their standings provisional,
    to be re-read after the landing ahead of them
    lands. Non-ready standings keep their classes;
    nothing is reordered by readiness, so the order
    a desk reads is the order watches were taken up."""
    ready = [row for row in standings if row["standing"] == "ready"]
    return {
        "next": ready[0]["pr"] if ready else 0,
        "ready": [row["pr"] for row in ready],
        "behind": [row["pr"] for row in ready[1:]],
    }


# ---------------------------------------------------------------------------
# the handler — ``gameright watch queue``.
# ---------------------------------------------------------------------------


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
    the base branch's read (--main-read), denominate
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
            "unread, so it cannot be denominated ready."
        )
    problem = f" ({row['problem']})" if row["problem"] else ""
    return f"#{pr}: unknown — no standing can be denominated{problem}."
