from __future__ import annotations
from pathlib import Path
from .. import (
    changelog,
    changelogland,
    changelogpool,
    generate,
    platformfact,
    watch,
    watchverdict,
)
from ..found import git_stand_down, github_stand_down, read_only_stand_down
from .git import Git
from .paths import _is_entry
from .plan import label_staleness


def label_check(state, entry, *, checkout, git=None, base_ref="origin/main",
                now=None) -> tuple[list[dict], dict]:
    """The label-staleness read for one registered PR
    (issue #669): judge the claimed changelog labels on
    the branch standing in ``checkout`` against the
    live chain at ``base_ref``, through the landing
    step's own plan — the same plan the reconcile act
    corrects by. Returns (events, outcome): the named
    "entry label stale" transition when the read finds
    a claim taken and it has not fired for this head.
    The read is the trigger and the whole of the
    watcher's part — nothing here renames, merges, or
    pushes; the correction is the landing step's and
    the act's. A checkout standing on another branch
    than the registration's, an unreadable base, or a
    chain no plan stands over (a pooled pool) checks
    nothing and says which."""
    repo, pr = entry["repo"], int(entry["pr"])
    git = git if git is not None else Git(checkout)
    if not git.fetch():
        return [], {"checked": False, "reason": "fetch-failed"}
    watched = entry.get("branch") or ""
    standing = git.current_branch()
    if watched and standing != watched:
        return [], {"checked": False, "reason": "wrong-branch", "branch": standing}
    if not git.rev_parse(base_ref):
        return [], {"checked": False, "reason": "base-unreadable"}
    sha = git.rev_parse("HEAD")
    if not sha:
        return [], {"checked": False, "reason": "no-head"}
    branch_entries = [p for p in git.diff_names(base_ref, "HEAD") if _is_entry(p)]
    stale = label_staleness(git, base_ref, branch_entries) if branch_entries else []
    if stale is None:
        return [], {"checked": False, "reason": "no-plan", "head": sha}
    watchverdict.note_label_stale(state, repo, pr, sha, stale)
    events = watchverdict._label_stale_transition(state, entry, sha, "label-check", now)
    return events, {"checked": True, "head": sha, "stale": stale}


def label_check_command(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch label-check``:
    read one registered PR's claimed changelog labels
    against the live chain from a checkout of its
    branch, and fire the named label-stale transition
    into the sink when a landing ahead has taken one."""
    repo, pr, problem = watch._repo_pr(ctx)
    if problem:
        return watch._refusal(ctx, [f"watch label-check: {problem} Nothing was written."], "bad-registration")
    checkout = str(getattr(ctx.args, "checkout", "") or "")
    if not checkout:
        return watch._refusal(ctx, ["watch label-check names the checkout of the PR's branch (--checkout). Nothing was written."], "bad-registration")
    down = git_stand_down(
        Path(checkout).expanduser(), "The label check",
        "the read of the checkout's chain against the claimed labels",
    )
    if down is not None:
        for line in down.lines:
            ctx.out.line(line)
        return down.status, dict(down.fields)
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return watch._refusal(ctx, [f"watch label-check: {problem} Nothing was written."], "bad-state")
    entry = watchverdict.find_registration(state, repo, pr)
    if entry is None:
        return watch._refusal(
            ctx,
            [f"watch label-check: {repo} #{pr} is not registered; register it first. Nothing was written."],
            "not-registered",
        )
    base_ref = str(getattr(ctx.args, "base_ref", "") or "") or "origin/main"
    events, outcome = label_check(state, entry, checkout=checkout, base_ref=base_ref)
    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)
    fields = {"repo": repo, "pr": pr, "events": len(events), "checked": outcome["checked"]}
    if outcome["checked"]:
        fields["head"] = outcome["head"]
        fields["stale"] = len(outcome["stale"])
        if events:
            event = events[0]
            ctx.out.line(
                f"fires: {event['title']} for {repo} #{pr} at {event['head_sha']} "
                f"(source: label-check) — remedy: {event['remedy']}."
            )
            for row in outcome["stale"]:
                ctx.out.line(
                    f"stale: {changelog.UNRELEASED_REL}/{row['name']} claims "
                    f"{row['claimed']}, taken — the chain assigns {row['assigned']}."
                )
            fields["transition"] = watchverdict.LABEL_STALE
        elif outcome["stale"]:
            ctx.out.line(
                f"watch label-check: {repo} #{pr} at {outcome['head']} stands "
                "stale, and the transition already fired for this head."
            )
        else:
            ctx.out.line(
                f"watch label-check: no claimed label stands stale for "
                f"{repo} #{pr} at {outcome['head']}."
            )
        return "PASS", fields
    reason = outcome["reason"]
    fields["reason"] = reason
    if reason == "no-plan":
        ctx.out.line(
            f"watch label-check: no landing plan stands over {repo} #{pr}'s "
            "chain (a pooled pool's names cannot collide, or the chain "
            "cannot be read) — the label-stale condition has nothing to "
            "fire on."
        )
        return "INFO", fields
    if reason == "wrong-branch":
        ctx.out.line(
            f"watch label-check: the checkout stands on "
            f"{outcome['branch'] or 'no branch'}, and the registration "
            f"watches {entry.get('branch') or 'another branch'}; nothing "
            "was read."
        )
        return "FAIL", fields
    ctx.out.line(f"watch label-check: the read failed for {repo} #{pr} ({reason}); nothing was judged.")
    fields["error"] = reason
    return "FAIL", fields
