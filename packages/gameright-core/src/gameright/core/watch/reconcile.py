from __future__ import annotations
import json
from pathlib import Path
from .. import watchverdict
from .registrations import _refusal, _repo_pr
from .state import append_events, load_state, save_state, state_path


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
