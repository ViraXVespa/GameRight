from .reconcile import reconcile_act
import json
from pathlib import Path
from .. import watch, watchverdict
from ..found import github_stand_down, read_only_stand_down


def reconcile_act_command(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch reconcile-act``:
    perform the reconciliation for one registered PR
    from a saved PR read and a checkout of its branch,
    firing the act's events into the sink."""
    repo, pr, problem = watch._repo_pr(ctx)
    if problem:
        return watch._refusal(ctx, [f"watch reconcile-act: {problem} Nothing was written."], "bad-registration")
    checkout = str(getattr(ctx.args, "checkout", "") or "")
    if not checkout:
        return watch._refusal(ctx, ["watch reconcile-act names the checkout of the PR's branch (--checkout). Nothing was written."], "bad-registration")
    for gate in (
        github_stand_down(
            Path(checkout).expanduser(), "The reconcile act",
            "the act's merge of the pull request and its label correction",
        ),
        read_only_stand_down(
            Path(checkout).expanduser(), "The reconcile act",
            "the act's merge of the pull request",
        ),
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            return gate.status, dict(gate.fields)
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return watch._refusal(ctx, [f"watch reconcile-act: {problem} Nothing was written."], "bad-state")
    entry = watchverdict.find_registration(state, repo, pr)
    if entry is None:
        return watch._refusal(
            ctx,
            [f"watch reconcile-act: {repo} #{pr} is not registered; register it first. Nothing was written."],
            "not-registered",
        )
    read_arg = str(getattr(ctx.args, "pr_read", "") or "")
    try:
        pr_read = json.loads(Path(read_arg).expanduser().read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return watch._refusal(ctx, [f"watch reconcile-act: the PR read at {read_arg} cannot be read ({exc})."], "bad-read")
    if not isinstance(pr_read, dict):
        return watch._refusal(ctx, [f"watch reconcile-act: the PR read at {read_arg} is not a pull-request read (no object at its head)."], "bad-read")
    events, outcome = reconcile_act(state, entry, pr_read=pr_read, checkout=checkout)
    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)
    fields = {"repo": repo, "pr": pr, "events": len(events), "acted": outcome["acted"]}
    if outcome["acted"]:
        ctx.out.line(
            f"reconciled: {repo} #{pr} — base merged in; new head {outcome['head']}; "
            "CI re-settles on the reconciled head."
        )
        fields["head"] = outcome["head"]
        return "PASS", fields
    reason = outcome["reason"]
    if reason == "flagged":
        flag = next(e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION)
        ctx.out.line(f"flags: {flag['flag']} for {repo} #{pr} — issue: {flag['issue']}")
        fields["flag"] = outcome["flag"]
        return "PASS", fields
    if reason in ("checkout-failed", "commit-failed", "push-failed"):
        ctx.out.line(f"watch reconcile-act: the act failed ({reason}) for {repo} #{pr}; the failure is counted in the watch state.")
        fields["error"] = reason
        return "FAIL", fields
    ctx.out.line(f"watch reconcile-act: nothing to reconcile for {repo} #{pr} ({reason}).")
    fields["reason"] = reason
    return "INFO", fields
