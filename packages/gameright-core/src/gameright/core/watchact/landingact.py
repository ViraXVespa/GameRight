from __future__ import annotations

"""The standing landing act and its command (issue
#2188): the judgment in :mod:`.landing` performed —
the statement and the merge in one act, a refusal
stated on the PR's face as the exception's signal.
The seams (the board, the record, the merge, the
face read) inject for the suite's proof, as the
reconcile act's do.

The merge's second half is the changelog
assignment (DD #3131): where a checkout root stands
in the act's configuration, the merge act runs on
the merged tree in the same act — the performance
in :mod:`.landingassign` — and landings the act
does not drive are the landing consumer's
post-merge leg's, over the identical performance.
"""
from pathlib import Path

from .. import watch, watchverdict
from .landing import (
    STATEMENT_HEAD,
    assignment_refusal,
    assignment_statement,
    composition_refusal_head,
    judge_landing,
    refusal,
    statement,
)
from .landingassign import default_assign
from .landingboard import default_board, default_face, default_merge
from .ledger import default_record

#: Reasons that are waits, not refusals: the ground
#: moves on its own (checks settle, GitHub computes
#: mergeability, a draft is readied) and the next
#: crank re-judges. Nothing is posted for a wait.
_WAITS = ("unsettled", "mergeable-unread", "draft", "not-open")


def run_land(state, entry, *, board=default_board,
             record=None, merge=None, face=None, now=None,
             assign=None, checkout_root=None):
    """Run the landing act for one PR. Returns
    (events, outcome): the outcome names ``acted``
    and the reason; the events carry the one
    standing-landing event on an act or a refusal,
    for the caller's sink.

    On a landing, the merge act's assignment runs as
    the landing's second half where a checkout root
    stands in the act's configuration (DD #3131):
    the standing invocation on the merged tree, its
    mechanical commit pushed as part of the landing,
    its outcome stated on the PR's face where it
    assigned or refused. Where no root stands, the
    assignment stands down by name in the outcome —
    it is the landing consumer's post-merge leg's
    work, in the leg's deployment form — and no
    seat's hand performs it in the act's place."""
    if record is None:
        record = default_record
    if merge is None:
        merge = default_merge
    if face is None:
        face = default_face
    if assign is None:
        assign = default_assign
    repo, pr = entry["repo"], int(entry["pr"])
    try:
        facts = board(repo, pr)
    except Exception as exc:  # the board is the act's only eye
        return [], {"acted": False, "reason": "board-unreadable",
                    "error": str(exc)}
    sha = str(facts.get("head_sha") or "")
    try:
        bodies = face(repo, pr)
    except Exception:
        bodies = []
    # The face's standing cure (GR #2884): a
    # composition refusal naming the standing head
    # is a cure standing the judgment reads, folded
    # into the facts before it judges — the same
    # face read the act's own dedupe takes below.
    facts = {**facts,
             "composition_refused":
                 composition_refusal_head(bodies) == sha
                 and bool(sha)}
    outcome = judge_landing(facts)
    outcome["head_sha"] = sha
    if outcome["reason"] == "not-open":
        return [], outcome
    marker = f"{STATEMENT_HEAD} — head {sha}"
    stated = any(marker in body for body in bodies)
    if stated:
        return [], {**outcome, "acted": False,
                    "reason": "already-stated"}
    events: list[dict] = []
    if outcome["land"]:
        posted = bool(record(repo, pr, statement(facts, outcome)))
        merged, detail = merge(repo, pr, sha)
        if not merged:
            record(repo, pr, "\n".join([
                f"**{STATEMENT_HEAD} — head {sha}: the merge "
                "refused.**",
                "",
                f"- the ground: {detail}",
                "",
                "The PR stands unlanded; the act re-judges "
                "on the next movement (GR #2188).",
            ]))
            return [], {**outcome, "acted": False,
                        "reason": "merge-refused", "error": detail}
        assignment = _run_assignment(
            assign, repo, facts, detail,
            checkout_root=checkout_root)
        if assignment["form"] == "assigned":
            record(repo, pr, assignment_statement(
                {**facts, "merge_sha": detail}, assignment))
        elif assignment["form"] == "refused":
            record(repo, pr, assignment_refusal(
                {**facts, "merge_sha": detail}, assignment))
        outcome = {**outcome, "acted": True, "merge_sha": detail,
                   "recorded": posted, "assignment": assignment}
        events.append({
            "transition": "standing-landing",
            "repo": repo, "pr": pr, "head_sha": sha,
            "merge_sha": detail,
            "assignment": {
                "form": assignment["form"],
                "assigned": assignment.get("assigned") or [],
                "ground": assignment.get("ground") or "",
            },
            "mark_card": outcome["mark_card"],
            "destination": entry.get("destination"),
        })
        return events, outcome
    if outcome["reason"] not in _WAITS:
        posted = bool(record(repo, pr, refusal(facts, outcome)))
        outcome = {**outcome, "acted": False, "recorded": posted}
        events.append({
            "transition": "standing-landing-refused",
            "repo": repo, "pr": pr, "head_sha": sha,
            "reason": outcome["reason"],
            "mark_card": outcome["mark_card"],
            "destination": entry.get("destination"),
        })
    return events, outcome


def _run_assignment(assign, repo, facts, merge_sha, *,
                    checkout_root):
    """The landing's second half (DD #3131): the
    merge act on the merged tree, through the
    assignment seam. No checkout root in the act's
    configuration stands the assignment down by
    name; a seam that raises is a refusal with the
    exception as its ground — the landing stands
    either way, and the post-merge leg owns what
    the act could not perform."""
    if checkout_root is None:
        return {"form": "stood-down", "assigned": [],
                "ground": "no checkout root stands in this "
                          "act's configuration — the "
                          "assignment is the landing "
                          "consumer's post-merge leg's work"}
    try:
        return assign(
            repo, str(facts.get("base_ref") or "main"),
            merge_sha, checkout_root=checkout_root)
    except Exception as exc:
        return {"form": "refused", "assigned": [],
                "ground": f"the assignment seam refused: {exc}"}


def _assignment_line(assignment: dict) -> str:
    """The landed line's assignment clause (DD
    #3131): what the merge act did on the merged
    tree, in the act's own answer's terms."""
    form = assignment.get("form", "")
    if form == "assigned":
        return ("the merge act assigned "
                + ", ".join(assignment.get("assigned") or [])
                + " on the merged tree, its mechanical "
                "commit pushed as part of the landing")
    if form == "none":
        return ("the merged tree carried no versionless "
                "entry — nothing for the merge act to assign")
    if form == "refused":
        return ("the merge act's assignment refused: "
                + str(assignment.get("ground", ""))
                + " — the refusal stands on the PR's face "
                "and the post-merge leg owns the standing "
                "entries")
    return ("the assignment stands for the landing "
            "consumer's post-merge leg ("
            + str(assignment.get("ground", "")) + ")")


def land_command(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch land``: judge one
    PR and, where it stands settled green, land it as
    a standing act — the statement and the merge in
    the same act, a refusal stated on its face as the
    exception's signal. An unregistered PR is
    registered in the act under the act's own
    destination (``watch unregister`` reverses it)."""
    repo, pr, problem = watch._repo_pr(ctx)
    if problem:
        return watch._refusal(
            ctx, [f"watch land: {problem} Nothing was written."],
            "bad-registration")
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return watch._refusal(
            ctx, [f"watch land: {problem} Nothing was written."],
            "bad-state")
    entry = watchverdict.find_registration(state, repo, pr)
    registered_here = False
    if entry is None:
        entry = watchverdict.register(state, repo, pr, "watch-land")
        registered_here = True
    checkout_root = getattr(ctx.args, "checkout_root", "") or None
    seams = {}
    if checkout_root is not None:
        seams["checkout_root"] = checkout_root
    events, outcome = run_land(state, entry, **seams)
    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)
    fields = {"repo": repo, "pr": pr, "events": len(events),
              "acted": bool(outcome.get("acted")),
              "reason": outcome.get("reason", "")}
    if registered_here:
        fields["registered"] = "watch-land"
    head = f"watch land: {repo} #{pr}"
    if outcome.get("acted"):
        mark = outcome.get("mark_card")
        form = (f" for critical-marked GR #{mark}"
                if mark is not None else "")
        assignment = outcome.get("assignment") or {}
        fields["assignment"] = assignment.get("form", "")
        if assignment.get("assigned"):
            fields["assigned"] = ",".join(assignment["assigned"])
        ctx.out.line(
            f"{head} — landed as a standing act at "
            f"{outcome.get('merge_sha', '')}{form}; the "
            "statement stands on the PR's face; "
            + _assignment_line(assignment))
        fields["merge_sha"] = outcome.get("merge_sha", "")
        return "PASS", fields
    reason = outcome.get("reason", "")
    if reason == "board-unreadable":
        ctx.out.line(
            f"{head} — the board could not be read: "
            f"{outcome.get('error', '')}. Nothing was written.")
        return "FAIL", fields
    if reason == "merge-refused":
        ctx.out.line(
            f"{head} — judged settled green, but the merge "
            f"refused: {outcome.get('error', '')}. The refusal "
            "stands on the PR's face.")
        return "FAIL", fields
    ctx.out.line(
        f"{head} — stood down ({reason}); no hand was needed "
        "and none acted.")
    return "PASS", fields
