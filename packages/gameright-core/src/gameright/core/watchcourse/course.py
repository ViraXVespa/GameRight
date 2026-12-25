from __future__ import annotations
from pathlib import Path
from .. import suiterun, watch, watchact, watchverdict
from ..found import github_stand_down, read_only_stand_down
from .board import default_board
from .speciate import speciate


def _stop_record(stop: dict) -> str:
    lines = [
        "Reconciliation course — stopped before any act (issue #1929).",
        "",
        f"- the course speciated {stop['check']}'s red from its own "
        f"lines as {stop['species']}: no staleness tell names it, so "
        "the course does not serve this PR",
    ]
    for line in stop.get("lines") or []:
        lines.append(f"- the lines read: {line}")
    lines.append(
        "- the PR stands untouched past this stop: no merge was "
        "made, nothing was pushed"
    )
    return "\n".join(lines)


def _flag_record(flag: dict) -> str:
    return "\n".join([
        "Reconciliation course — stopped (issue #1929).",
        "",
        f"- the reconcile act flagged {flag.get('flag') or 'a defect'} "
        "over the composed tree, and the course pushed nothing",
        f"- the ground: {flag.get('issue') or ''}",
        "- the PR stands as it stood; the course's local work stands "
        "unpushed in its checkout",
    ])


def run_course(state, entry, *, board, checkout, record=None, reprove=None,
               act=None, now=None) -> tuple[list[dict], dict]:
    """Run the course for one registered PR. Returns
    (events, outcome) in the reconcile act's shape.
    The course reads the board, speciates the red, and
    — only on a whole staleness read — completes the
    stale-course condition for the head and hands the
    PR to the reconcile act in its course form. Every
    other standing is a stop or a stand-down, stated
    in the outcome and, where the card's acceptance
    names it, on the PR's face through the record
    seam."""
    if act is None:
        act = watchact.reconcile_act
    if record is None:
        record = watchact.default_record
    repo, pr = entry["repo"], int(entry["pr"])
    try:
        read = board(repo, pr)
    except Exception as exc:  # the board is the course's only eye
        return [], {"acted": False, "reason": "board-unreadable",
                    "error": str(exc)}
    pr_obj = read["pr"]
    sha = (pr_obj.get("head") or {}).get("sha") or ""
    verdict = watchverdict.verdict_for_runs(read["runs"])
    if not verdict["settled"]:
        return [], {"acted": False, "reason": "unsettled",
                    "head_sha": sha}
    mergeable = watchverdict.mergeable_from_pr(pr_obj)
    if verdict["verdict"] == "green":
        if mergeable == "conflicting":
            return [], {"acted": False, "reason": "green-conflicted",
                        "head_sha": sha}
        return [], {"acted": False, "reason": "green", "head_sha": sha}
    if not read["failing"]:
        return [], {"acted": False, "reason": "no-failing-lines",
                    "head_sha": sha}
    speciated, stop = speciate(read["failing"])
    if stop is not None:
        posted = bool(record(repo, pr, _stop_record(stop)))
        return [], {"acted": False, "reason": "speciation-stop",
                    "head_sha": sha, "recorded": posted, **stop}
    events: list[dict] = []
    events += watchverdict.apply_check_runs(
        state, repo, pr, {"check_runs": read["runs"]},
        pr_read={"pull_request": pr_obj}, now=now,
    )
    watchverdict.note_stale_course(state, repo, pr, sha, speciated)
    events += watchverdict._stale_course_transition(
        state, entry, sha, "reconcile-course", now,
    )
    act_events, outcome = act(
        state, entry, pr_read=pr_obj, checkout=checkout,
        record=record, reprove=reprove, now=now,
    )
    events += act_events
    outcome = {**outcome, "course": watchverdict.STALE_COURSE,
               "speciated": speciated, "head_sha": sha}
    if outcome.get("flag"):
        flag = next(
            (event for event in act_events
             if event.get("transition") == watchverdict.FLAG_TRANSITION),
            {},
        )
        posted = bool(record(repo, pr, _flag_record(flag)))
        outcome["recorded"] = posted
    return events, outcome


def reconcile_course_command(ctx):
    """``gameright watch reconcile-course`` — run the
    stale-PR merge-up and regeneration course for one
    PR: speciate its red from the failing checks' own
    lines, and on a whole staleness read carry it to a
    regenerated, re-banked head through the reconcile
    act, unattended. An unregistered PR is registered
    in the act under the course's own destination (the
    registration is how the act's events carry a
    destination; ``watch unregister`` reverses it).
    The course never lands the PR and never cures a
    defect: a defect red, an indeterminate red, or a
    true merge conflict stops it, with the stop and
    its ground stated on the PR's face."""
    repo, pr, problem = watch._repo_pr(ctx)
    if problem:
        return ctx.fail(f"watch reconcile-course: {problem}")
    checkout = ctx.args.checkout
    if not checkout:
        return ctx.fail(
            "watch reconcile-course takes --checkout <path>: the "
            "course works in a checkout of the PR's branch"
        )
    refusal = github_stand_down(ctx, repo, checkout) \
        or read_only_stand_down(ctx, checkout)
    if refusal is not None:
        return refusal
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return ctx.fail(f"watch reconcile-course: {problem}")
    entry = watchverdict.find_registration(state, repo, pr)
    registered_here = False
    if entry is None:
        entry = watchverdict.register(
            state, repo, pr, "reconcile-course",
        )
        registered_here = True
    events, outcome = run_course(
        state, entry, board=default_board, checkout=checkout,
    )
    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)
    head = ["watch reconcile-course", f"repo={repo}", f"pr={pr}"]
    if registered_here:
        head.append("registered=reconcile-course")
    if outcome.get("acted"):
        return ctx.result(
            "PASS", *head,
            f"head={outcome['head_sha']}",
            f"new_head={outcome['head']}",
            "the course carried the PR to a regenerated, "
            "re-banked head; a fresh CI round settles on it",
            fields={
                "acted": True,
                "head_sha": outcome["head_sha"],
                "new_head": outcome["head"],
            },
        )
    reason = outcome.get("reason") or ""
    if outcome.get("flag"):
        return ctx.result(
            "PASS", *head,
            f"flag={outcome['flag']}",
            "the course stopped at the act's flag and pushed "
            "nothing; the stop stands on the PR's face",
            fields={"acted": False, "flag": outcome["flag"],
                    "recorded": bool(outcome.get("recorded"))},
        )
    if reason == "speciation-stop":
        return ctx.result(
            "PASS", *head,
            f"check={outcome['check']}",
            f"species={outcome['species']}",
            "the course stopped before any act; the stop and "
            "its ground stand on the PR's face",
            fields={"acted": False, "stop": outcome["species"],
                    "check": outcome["check"],
                    "recorded": bool(outcome.get("recorded"))},
        )
    if reason == "board-unreadable":
        return ctx.fail(
            "watch reconcile-course could not read the board: "
            + outcome.get("error", "")
        )
    if reason == "no-failing-lines":
        return ctx.fail(
            "watch reconcile-course: the board read carried no "
            "failing-check lines to speciate; the course does not "
            "act on a red it cannot read"
        )
    if reason == "unsettled":
        return ctx.result(
            "INFO", *head,
            "the PR's checks have not settled; the course "
            "does not act on an unsettled head",
            fields={"acted": False, "reason": reason},
        )
    if reason == "green-conflicted":
        return ctx.result(
            "INFO", *head,
            "the PR stands green and conflicting: the "
            "green-unmergeable transition's standing case, "
            "served by watch reconcile-act",
            fields={"acted": False, "reason": reason},
        )
    if reason == "green":
        return ctx.result(
            "INFO", *head,
            "the PR stands green; there is no red for the "
            "course to speciate",
            fields={"acted": False, "reason": reason},
        )
    if reason in ("not-triggered", "already-reconciled", "not-conflicting"):
        return ctx.result(
            "INFO", *head,
            f"the course stood down: {reason}",
            fields={"acted": False, "reason": reason},
        )
    return ctx.result(
        "INFO", *head,
        f"the course stood down: {reason or 'no act'}",
        fields={"acted": False, "reason": reason},
    )
