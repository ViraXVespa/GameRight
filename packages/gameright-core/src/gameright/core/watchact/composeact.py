from __future__ import annotations

"""The composition act performed (DD #3095 slice 2;
GR #2511): the judgment in :mod:`.compose`
orchestrated — the board read, the checkout's
ground, the face dedupe, the performance in
:mod:`.composeperform`, the statement or refusal on
the PR's face — and the act's command. The seams
(the board, the face read, the record, the ground,
the performance) inject for the suite's proof, as
the landing act's do.

The checkout is a crank surface in the course
consumer's form (GR #1976): a standing clone per
repository and a worktree of the PR's branch,
re-prepared fresh per crank by the consumer that
summons the act — the act reads the checkout
standing on the branch at the judged head and
leaves it standing there. Nothing in the checkout
is a record; the record is the PR's face.
"""
from pathlib import Path

from .. import watch, watchverdict
from ..found import github_stand_down, read_only_stand_down
from .compose import (
    STATEMENT_HEAD,
    judge_composition,
    refusal,
    statement,
)
from .composeperform import (
    default_board,
    default_disarm,
    default_record,
    ground_facts,
    perform_composition,
)
from .landingboard import default_face


def run_compose(state, entry, *, checkout,
                board=default_board, face=None,
                record=None, ground=None, perform=None,
                disarm=None):
    """Run the composition act for one PR. Returns
    (events, outcome): the outcome names ``acted``
    and the reason; the events carry the one
    composition event on an act or a refusal, for the
    caller's sink."""
    if face is None:
        face = default_face
    if record is None:
        record = default_record
    if ground is None:
        ground = ground_facts
    if perform is None:
        perform = perform_composition
    if disarm is None:
        disarm = default_disarm
    repo, pr = entry["repo"], int(entry["pr"])
    try:
        facts = board(repo, pr)
    except Exception as exc:  # the board is the act's only eye
        return [], {"acted": False, "reason": "board-unreadable",
                    "error": str(exc)}
    if str(facts.get("state") or "") != "open":
        return [], {"acted": False, "reason": "not-open"}
    try:
        ground_read = ground(checkout, facts)
    except Exception as exc:
        return [], {"acted": False,
                    "reason": "checkout-unreadable",
                    "error": str(exc)}
    facts = {**facts, **ground_read, "repo": repo}
    if str(ground_read.get("head_sha_local") or "") != \
            str(facts.get("head_sha") or ""):
        # The checkout does not stand on the judged
        # head: its ground is another head's. Nothing
        # is judged on it — the consumer's next
        # preparation stands it right.
        return [], {"acted": False, "reason": "checkout-stale"}
    outcome = judge_composition(facts)
    if not outcome["compose"]:
        return [], {**outcome, "acted": False}
    pre_head = str(facts.get("pre_head") or "")
    tip = str(facts.get("tip_sha") or "")
    marker = f"{STATEMENT_HEAD} — head {pre_head} at tip {tip}"
    try:
        bodies = face(repo, pr)
    except Exception:
        bodies = []
    if any(marker in body for body in bodies):
        return [], {**outcome, "acted": False,
                    "reason": "already-stated"}
    result = perform(checkout, facts, ground_read)
    events: list[dict] = []
    if result.get("acted"):
        facts["pre_head"] = result.get("pre_head", pre_head)
        posted = bool(record(repo, pr, statement(facts, result)))
        events.append({
            "transition": "standing-composition",
            "repo": repo, "pr": pr,
            "head_sha": facts["pre_head"], "tip": tip,
            "new_head": result.get("new_head", ""),
            "destination": entry.get("destination"),
        })
        return events, {**outcome, "acted": True,
                        "new_head": result.get("new_head", ""),
                        "recorded": posted}
    if result.get("reason") == "push-refused":
        return [], {**outcome, "acted": False,
                    "reason": "push-refused",
                    "error": result.get("error", "")}
    # The refusal holds the landing (GR #2884): the
    # disarm is taken before the statement composes,
    # so the statement states the hold as it stands —
    # a disarm that refuses leaves the refusal
    # advisory against the platform's hand, named in
    # its own text, never dressed as a gate.
    disarmed, disarm_detail = disarm(repo, pr)
    result = {**result, "disarmed": disarmed}
    if not disarmed:
        result["disarm_error"] = disarm_detail
    posted = bool(record(repo, pr, refusal(facts, result)))
    events.append({
        "transition": "standing-composition-refused",
        "repo": repo, "pr": pr,
        "head_sha": pre_head, "tip": tip,
        "reason": result.get("reason", ""),
        "destination": entry.get("destination"),
    })
    return events, {**outcome, "acted": False,
                    "reason": result.get("reason", ""),
                    "ground": result.get("ground", ""),
                    "disarmed": disarmed,
                    "recorded": posted}


def compose_command(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch compose``: judge
    one DepthDriver PR from its board and, where its
    composition is owed, perform it in the checkout
    of its branch — the composition pushed to the
    branch and stated on the PR's face in the same
    act, a refusal stated as the exception's signal.
    An unregistered PR is registered in the act under
    the act's own destination (``watch unregister``
    reverses it)."""
    repo, pr, problem = watch._repo_pr(ctx)
    if problem:
        return watch._refusal(
            ctx, [f"watch compose: {problem} Nothing was written."],
            "bad-registration")
    checkout = str(getattr(ctx.args, "checkout", "") or "")
    if not checkout:
        return watch._refusal(
            ctx,
            ["watch compose names the checkout of the PR's "
             "branch (--checkout). Nothing was written."],
            "bad-registration")
    for gate in (
        github_stand_down(
            Path(checkout).expanduser(), "The composition act",
            "the act's composition push to the pull request's "
            "branch",
        ),
        read_only_stand_down(
            Path(checkout).expanduser(), "The composition act",
            "the act's composition push",
        ),
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            return gate.status, dict(gate.fields)
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return watch._refusal(
            ctx, [f"watch compose: {problem} Nothing was written."],
            "bad-state")
    entry = watchverdict.find_registration(state, repo, pr)
    registered_here = False
    if entry is None:
        entry = watchverdict.register(state, repo, pr,
                                      "watch-compose")
        registered_here = True
    events, outcome = run_compose(state, entry, checkout=checkout)
    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)
    fields = {"repo": repo, "pr": pr, "events": len(events),
              "acted": bool(outcome.get("acted")),
              "reason": outcome.get("reason", "")}
    if registered_here:
        fields["registered"] = "watch-compose"
    head = f"watch compose: {repo} #{pr}"
    if outcome.get("acted"):
        ctx.out.line(
            f"{head} — composed as a standing act at "
            f"{outcome.get('new_head', '')}; the statement "
            "stands on the PR's face.")
        fields["new_head"] = outcome.get("new_head", "")
        return "PASS", fields
    reason = outcome.get("reason", "")
    if reason in ("board-unreadable", "checkout-unreadable"):
        ctx.out.line(
            f"{head} — the act could not read its ground: "
            f"{outcome.get('error', '')}. Nothing was written.")
        return "FAIL", fields
    if reason == "push-refused":
        ctx.out.line(
            f"{head} — the composition was performed but the "
            f"push refused: {outcome.get('error', '')}. "
            "Nothing stands on the branch.")
        return "FAIL", fields
    if reason in ("function-refused", "merge-conflict",
                  "tip-unfetchable",
                  "work-over-composition",
                  "composition-unreadable", "reset-refused",
                  "commit-refused"):
        ctx.out.line(
            f"{head} — the act refuses ({reason}): "
            f"{outcome.get('ground', '')} The refusal stands "
            "on the PR's face.")
        fields["ground"] = outcome.get("ground", "")
        fields["disarmed"] = bool(outcome.get("disarmed"))
        return "PASS", fields
    ctx.out.line(
        f"{head} — stood down ({reason}); no hand was needed "
        "and none acted.")
    return "PASS", fields
