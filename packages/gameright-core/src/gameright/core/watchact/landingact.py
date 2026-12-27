from __future__ import annotations

"""The standing landing act and its command (issue
#2188): the judgment in :mod:`.landing` performed —
the statement and the merge in one act, a marked
refusal stated on the PR's face, an unmarked PR's
stand-down named only in the outcome. The seams (the
board, the record, the merge, the face read) inject
for the suite's proof, as the reconcile act's do.
"""
from pathlib import Path

from .. import watch, watchverdict
from .landing import STATEMENT_HEAD, judge_landing, refusal, statement
from .landingboard import default_board, default_face, default_merge
from .ledger import default_record

#: Reasons that are waits, not refusals: the ground
#: moves on its own (checks settle, GitHub computes
#: mergeability, a draft is readied) and the next
#: crank re-judges. Nothing is posted for a wait.
_WAITS = ("unsettled", "mergeable-unread", "draft", "not-open")


def run_land(state, entry, *, board=default_board,
             record=None, merge=None, face=None, now=None):
    """Run the landing act for one PR. Returns
    (events, outcome): the outcome names ``acted``
    and the reason; the events carry the one
    standing-landing event on an act or a marked
    refusal, for the caller's sink."""
    if record is None:
        record = default_record
    if merge is None:
        merge = default_merge
    if face is None:
        face = default_face
    repo, pr = entry["repo"], int(entry["pr"])
    try:
        facts = board(repo, pr)
    except Exception as exc:  # the board is the act's only eye
        return [], {"acted": False, "reason": "board-unreadable",
                    "error": str(exc)}
    sha = str(facts.get("head_sha") or "")
    outcome = judge_landing(facts)
    outcome["head_sha"] = sha
    if outcome["reason"] == "not-open":
        return [], outcome
    marker = f"{STATEMENT_HEAD} — head {sha}"
    try:
        stated = any(marker in body for body in face(repo, pr))
    except Exception:
        stated = False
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
                "The PR stands unlanded; the lane re-judges "
                "on the next movement (GR #2188).",
            ]))
            return [], {**outcome, "acted": False,
                        "reason": "merge-refused", "error": detail}
        outcome = {**outcome, "acted": True, "merge_sha": detail,
                   "recorded": posted}
        events.append({
            "transition": "standing-landing",
            "repo": repo, "pr": pr, "head_sha": sha,
            "merge_sha": detail,
            "mark_card": outcome["mark_card"],
            "destination": entry.get("destination"),
        })
        return events, outcome
    if outcome["mark_card"] is not None and \
            outcome["reason"] not in _WAITS:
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


def land_command(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch land``: judge one
    PR and, where it stands critical-marked and
    settled green, land it as a standing act — the
    statement and the merge in the same act, the
    refusal of a marked PR stated on its face, an
    unmarked PR's stand-down named only here. An
    unregistered PR is registered in the act under
    the act's own destination (``watch unregister``
    reverses it)."""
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
    events, outcome = run_land(state, entry)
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
        ctx.out.line(
            f"{head} — landed as a standing act at "
            f"{outcome.get('merge_sha', '')} for critical-marked "
            f"GR #{outcome.get('mark_card')}; the statement "
            "stands on the PR's face.")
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
            f"{head} — judged settled green and marked, but the "
            f"merge refused: {outcome.get('error', '')}. The "
            "refusal stands on the PR's face.")
        return "FAIL", fields
    ctx.out.line(
        f"{head} — stood down ({reason}); no hand was needed "
        "and none acted.")
    return "PASS", fields
