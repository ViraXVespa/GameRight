"""The PR watcher's commands (issue #616): registration
and the reconciler — two of the doors into
``watchverdict``'s pure core. The webhook service and the
payload-replay command live in ``watchserve``.

The state file is the watcher's one record: registrations
(who watches which PR, and where its event goes), the
facts folded in, and what already fired. It lives outside
any repo tree — ``--state`` names it, else
``$GAMERIGHT_WATCH_STATE``, else ``watch.json`` under the
user's state directory — because a registration is a fact
about the watching machine, not about a tree. The webhook
secret is never in it: the state file names destinations,
never credentials. Every handler here is thin by design —
read the state, call the core, write it back, print what
happened in plain words; the judging is the core's alone.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import watchverdict

STATE_ENV = "GAMERIGHT_WATCH_STATE"


def default_state_path() -> Path:
    named = os.environ.get(STATE_ENV)
    if named:
        return Path(named).expanduser()
    return Path.home() / ".local" / "state" / "gameright" / "watch.json"


def state_path(ctx) -> Path:
    named = str(getattr(ctx.args, "state", "") or "")
    return Path(named).expanduser() if named else default_state_path()


def load_state(path: Path) -> tuple[dict, str]:
    """(state, problem): a missing file is a fresh state,
    never an error. An unreadable or misshapen file is a
    problem in plain words, and the caller refuses rather
    than starting over it: a silent reset would drop
    registrations and fired records, and dropped fired
    records refire."""
    if not path.is_file():
        return watchverdict.new_state(), ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return watchverdict.new_state(), f"the watch state at {path} cannot be read ({exc})"
    if not isinstance(data, dict) or not isinstance(data.get("registrations"), list):
        return watchverdict.new_state(), f"the watch state at {path} is not a watch state (no registrations list)"
    for key, kind in (
        ("runs", dict), ("suites", dict), ("fired", list), ("mergeable", dict),
        ("label_stale", dict), ("base_fact", dict), ("stale_course", dict),
        ("reconciled", list), ("reconcile_failures", dict),
        ("main", dict), ("residuals", dict),
    ):
        if not isinstance(data.get(key), kind):
            data[key] = kind()
    return data, ""


def save_state(path: Path, state: dict) -> None:
    """Write the state whole, via a sibling temp file, so
    a crash mid-write never leaves half a state behind."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def append_events(sink: Path, events: list[dict]) -> None:
    """Append event records to the sink, one JSON object
    per line: the sink is the destination's inbox, and a
    line is the unit the desk consumes."""
    sink.parent.mkdir(parents=True, exist_ok=True)
    with sink.open("a", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, sort_keys=True) + "\n")


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    for line in lines:
        ctx.out.line(line)
    return "FAIL", {"error": error}


def _repo_pr(ctx) -> tuple[str, int, str]:
    """(repo, pr, problem) from the run's arguments."""
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    raw = getattr(ctx.args, "pr", 0) or 0
    try:
        pr = int(raw)
    except (TypeError, ValueError):
        return repo, 0, f"--pr {raw!r} is not a PR number."
    if not repo or "/" not in repo:
        return repo, pr, "the watch commands name a repo as OWNER/REPO (--repo)."
    if pr <= 0:
        return repo, pr, "the watch commands name a PR number (--pr)."
    return repo, pr, ""


def register(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch register``."""
    repo, pr, problem = _repo_pr(ctx)
    destination = str(getattr(ctx.args, "destination", "") or "").strip()
    if not problem and not destination:
        problem = "registration names where the settled event goes (--destination)."
    if problem:
        return _refusal(ctx, [f"watch register: {problem} Nothing was written."], "bad-registration")
    path = state_path(ctx)
    state, problem = load_state(path)
    if problem:
        return _refusal(ctx, [f"watch register: {problem} Nothing was written."], "bad-state")
    branch = str(getattr(ctx.args, "branch", "") or "").strip()
    watchverdict.register(state, repo, pr, destination, branch)
    save_state(path, state)
    ctx.out.line(
        f"watching {repo} #{pr}: its settled CI event goes to {destination} "
        f"(state: {path})."
    )
    return "PASS", {"repo": repo, "pr": pr, "destination": destination}


def unregister(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch unregister``."""
    repo, pr, problem = _repo_pr(ctx)
    if problem:
        return _refusal(ctx, [f"watch unregister: {problem} Nothing was written."], "bad-registration")
    path = state_path(ctx)
    state, problem = load_state(path)
    if problem:
        return _refusal(ctx, [f"watch unregister: {problem} Nothing was written."], "bad-state")
    if not watchverdict.unregister(state, repo, pr):
        return _refusal(
            ctx,
            [f"watch unregister: no registration stands for {repo} #{pr}; nothing was removed."],
            "not-registered",
        )
    save_state(path, state)
    ctx.out.line(f"no longer watching {repo} #{pr} (state: {path}).")
    return "PASS", {"repo": repo, "pr": pr}


def registrations(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch list``: the standing
    registrations and what has fired, read from the state
    file. Reads only."""
    path = state_path(ctx)
    state, problem = load_state(path)
    if problem:
        return _refusal(ctx, [f"watch list: {problem}"], "bad-state")
    regs = state["registrations"]
    if not regs:
        ctx.out.line(f"no PRs are registered (state: {path}).")
    for entry in regs:
        branch = f" (branch {entry['branch']})" if entry.get("branch") else ""
        ctx.out.line(f"{entry['repo']} #{entry['pr']} -> {entry['destination']}{branch}")
    ctx.out.line(f"fired transitions on record: {len(state['fired'])}")
    return "INFO", {"registrations": len(regs), "fired": len(state["fired"])}


def reconcile(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch reconcile``: judge
    one saved check-runs read (the canonical
    ``get_check_runs`` output) for one registered PR and
    fire what it settles into the sink — the fallback for
    a missed delivery or a down endpoint. A saved PR
    read (--pr-read) rides along: its mergeable state
    judges the event record's mergeable field, and a
    settled-green PR standing conflicting fires the
    named green-unmergeable transition here too. A
    saved base fact (--base-fact) rides along the same
    way: a settled red failing only the
    generated-surfaces check, with the base moved under
    its head, fires the named generated-stale
    transition here too. The PR read's mergeable fact
    also completes the waiting-conflicted condition
    (issue #1576) for its head: a conflicting PR whose
    checks have not settled fires that transition here,
    where no verdict could speak for it."""
    repo, pr, problem = _repo_pr(ctx)
    if problem:
        return _refusal(ctx, [f"watch reconcile: {problem} Nothing was written."], "bad-registration")
    path = state_path(ctx)
    state, problem = load_state(path)
    if problem:
        return _refusal(ctx, [f"watch reconcile: {problem} Nothing was written."], "bad-state")
    if watchverdict.find_registration(state, repo, pr) is None:
        return _refusal(
            ctx,
            [f"watch reconcile: {repo} #{pr} is not registered; register it first. Nothing was written."],
            "not-registered",
        )
    read_arg = str(getattr(ctx.args, "check_runs", "") or "")
    try:
        payload = json.loads(Path(read_arg).expanduser().read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return _refusal(ctx, [f"watch reconcile: the check-runs read at {read_arg} cannot be read ({exc})."], "bad-read")
    pr_read = None
    pr_arg = str(getattr(ctx.args, "pr_read", "") or "")
    if pr_arg:
        try:
            pr_read = json.loads(Path(pr_arg).expanduser().read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            return _refusal(ctx, [f"watch reconcile: the PR read at {pr_arg} cannot be read ({exc})."], "bad-read")
        if not isinstance(pr_read, dict):
            return _refusal(ctx, [f"watch reconcile: the PR read at {pr_arg} is not a pull-request read (no object at its head)."], "bad-read")
    base_fact = None
    fact_arg = str(getattr(ctx.args, "base_fact", "") or "")
    if fact_arg:
        try:
            base_fact = json.loads(Path(fact_arg).expanduser().read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            return _refusal(ctx, [f"watch reconcile: the base fact at {fact_arg} cannot be read ({exc})."], "bad-read")
        if not isinstance(base_fact, dict):
            return _refusal(ctx, [f"watch reconcile: the base fact at {fact_arg} is not a base fact (no object at its head)."], "bad-read")
    events = watchverdict.apply_check_runs(state, repo, pr, payload, pr_read=pr_read, base_fact=base_fact)
    save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        append_events(Path(sink).expanduser(), events)
    for event in events:
        if event.get("transition") == watchverdict.FLAG_TRANSITION:
            ctx.out.line(
                f"flags: {event['flag']} for {repo} #{pr} at {event['head_sha']} "
                f"(source: reconcile) — issue: {event['issue']}"
            )
        elif event.get("transition"):
            ctx.out.line(
                f"fires: {event['title']} for {repo} #{pr} at {event['head_sha']} "
                f"(source: reconcile) — remedy: {event['remedy']}."
            )
        else:
            ctx.out.line(f"fires: {event['verdict']} for {repo} #{pr} at {event['head_sha']} (source: reconcile).")
    if not events:
        ctx.out.line(
            f"watch reconcile: the read for {repo} #{pr} settles nothing new — "
            "unsettled, or its verdict already fired."
        )
    fields = {"repo": repo, "pr": pr, "events": len(events)}
    verdicts = [event for event in events if event["verdict"]]
    if verdicts:
        fields["verdict"] = verdicts[-1]["verdict"]
    if any(event.get("transition") == watchverdict.UNMERGEABLE for event in events):
        fields["transition"] = watchverdict.UNMERGEABLE
    elif any(event.get("transition") == watchverdict.GENERATED_STALE for event in events):
        fields["transition"] = watchverdict.GENERATED_STALE
    elif any(event.get("transition") == watchverdict.WAITING_CONFLICTED for event in events):
        fields["transition"] = watchverdict.WAITING_CONFLICTED
    flags = [event["flag"] for event in events if event.get("transition") == watchverdict.FLAG_TRANSITION]
    if flags:
        fields["flag"] = flags[-1]
    return "PASS", fields
