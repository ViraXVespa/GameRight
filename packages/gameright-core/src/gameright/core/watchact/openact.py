from __future__ import annotations

"""The opening act performed (issue #2534, leg 1):
the claim read and effected in the board's own
form, the body composed with its closing pair, the
PR created, auto-merge armed in the same act, and
the PR registered with the watcher — one act,
beside the landing and composition acts. A refusal
stands before creation, naming its ground: an
opening never returns success standing claim-less
or unarmed. The seams (the form read, the issue
read, the three claim legs, creation, arming)
inject for the suite's proof, as the landing act's
do. The serve layer owns no part of it.
"""
from pathlib import Path

from .. import watch, watchverdict
from ..found import _root, github_stand_down, read_only_stand_down
from .open import compose_body
from .openboard import (
    ClaimReadProblem,
    default_arm,
    default_bot_claim,
    default_comment_claim,
    default_create,
    default_derived_claims,
    default_forms,
    default_issue_facts,
)

#: Refusals that are the act working as priced: the
#: opening stands refused before creation and the
#: command carries the reason, not a failure.
_REFUSALS = ("held-by-another", "issue-closed",
             "issue-blocked", "no-derived-hold",
             "claims-off", "claim-refused")


def _refused(reason, ground, **extra):
    return [], {"acted": False, "reason": reason,
                "ground": ground, **extra}


def run_open(*, repo, issue, branch, agent, title, body,
             base="", batch="", forms, issue_facts,
             bot_claim, derived_claims, comment_claim,
             create, arm):
    """Run the opening act for one issue. Returns
    (events, outcome): the outcome names ``acted``
    and the reason; on an opening, the events carry
    the one standing-opening event, for the caller's
    sink, and the outcome carries the PR."""
    try:
        facts = issue_facts(repo, issue)
    except Exception as exc:  # the board is the act's only eye
        return [], {"acted": False,
                    "reason": "board-unreadable",
                    "error": str(exc)}
    if str(facts.get("state") or "") != "open":
        return _refused(
            "issue-closed",
            f"{repo} #{issue} is not open — a claim "
            "on a closed issue stands nowhere it can "
            "be read. Nothing was created.")
    if "blocked" in (facts.get("labels") or []):
        return _refused(
            "issue-blocked",
            f"{repo} #{issue} carries the blocked "
            "label — the act does not open over a "
            "standing block. Nothing was created.")
    try:
        form = forms(repo)
    except ClaimReadProblem as exc:
        return [], {"acted": False,
                    "reason": "hold-unreadable",
                    "error": str(exc)}
    claim = ""
    if form == "off":
        return _refused(
            "claims-off",
            f"{repo}'s claims mode is off, declared "
            "in the status config at the run's root — "
            "the act declines there, as the claim act "
            "declines. Nothing was created.")
    if form == "bot":
        try:
            result = bot_claim(repo, issue, facts, agent, title)
        except Exception as exc:
            return [], {"acted": False,
                        "reason": "hold-unreadable",
                        "error": str(exc)}
        if result["standing"] == "other":
            return _refused(
                "held-by-another",
                f"{result['holder']} holds {repo} "
                f"#{issue} (via {result['via']}) — the "
                "first claim wins, and the act does "
                "not manufacture the collision. "
                "Nothing was created.",
                holder=result["holder"])
        claim = result["standing"]
    elif form == "assignment":
        try:
            holds = derived_claims(repo, issue)
        except ClaimReadProblem as exc:
            return [], {"acted": False,
                        "reason": "hold-unreadable",
                        "error": str(exc)}
        own = [h for h in holds
               if str(h.get("agent") or "") == agent]
        if own:
            claim = "standing"
        elif holds:
            first = holds[0]
            return _refused(
                "held-by-another",
                f"{first.get('agent') or ''} "
                f"({first.get('desk') or ''}) holds "
                f"{repo} #{issue} in the layer's "
                "derivation — the first claim wins. "
                "Nothing was created.",
                holder=str(first.get("agent") or ""))
        else:
            return _refused(
                "no-derived-hold",
                f"no derived hold stands for {agent} "
                f"on {repo} #{issue}: claiming on an "
                "assignment-form board is programmatic "
                "— the dispatch's start emission takes "
                "the claim — and the act does not "
                "manufacture one. Nothing was created.")
    else:  # the comment form: the standing claim act
        result = comment_claim(repo, issue, agent, batch)
        if not result["ok"]:
            return _refused(
                "claim-refused",
                "the standing claim act refused: "
                + " ".join(result["lines"][-2:]),
                error=result["error"])
        claim = "standing"
    composed = compose_body(issue, body)
    try:
        created = create(repo, branch, base, title, composed)
    except Exception as exc:
        return [], {"acted": False,
                    "reason": "create-refused",
                    "error": str(exc)}
    pr = int(created.get("number") or 0)
    armed, detail = arm(repo, pr, str(created.get("node_id") or ""))
    if not armed:
        return [], {"acted": False, "reason": "arm-failed",
                    "pr": pr, "url": created.get("url", ""),
                    "error": detail}
    events = [{
        "transition": "standing-opening",
        "repo": repo, "pr": pr, "issue": int(issue),
        "destination": "watch-open",
    }]
    return events, {"acted": True, "reason": "opened",
                    "pr": pr, "url": created.get("url", ""),
                    "form": form, "claim": claim}


def open_command(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch open``: perform
    one opening whole — the claim in the board's
    form, the composed body, the creation, the
    arming, and the watcher registration under the
    act's own destination (``watch unregister``
    reverses it)."""
    args = ctx.args
    repo = str(getattr(args, "repo", "") or "")
    issue = int(getattr(args, "issue", 0) or 0)
    branch = str(getattr(args, "branch", "") or "")
    agent = str(getattr(args, "agent", "") or "")
    title = str(getattr(args, "title", "") or "")
    missing = [name for name, value in (
        ("--repo", repo), ("--branch", branch),
        ("--agent", agent), ("--title", title))
        if not value]
    if "/" not in repo:
        missing.append("--repo (as OWNER/REPO)")
    if issue < 1:
        missing.append("--issue")
    if missing:
        return watch._refusal(
            ctx,
            [f"watch open names {', '.join(missing)} — "
             "an opening's target and identity are "
             "never guessed. Nothing was written."],
            "bad-opening")
    root = _root(ctx)
    requester = str(getattr(args, "requester", "") or "")
    for gate in (
        github_stand_down(
            root, "The opening act",
            "the act's claim and pull request on the board"),
        read_only_stand_down(
            root, "The opening act",
            "the act's claim and pull request"),
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            return gate.status, dict(gate.fields)
    events, outcome = run_open(
        repo=repo, issue=issue, branch=branch, agent=agent,
        title=title,
        body=str(getattr(args, "body", "") or ""),
        base=str(getattr(args, "base", "") or ""),
        batch=str(getattr(args, "batch", "") or ""),
        forms=default_forms(root, requester),
        issue_facts=default_issue_facts,
        bot_claim=default_bot_claim,
        derived_claims=default_derived_claims(root, requester),
        comment_claim=default_comment_claim(root, requester),
        create=default_create, arm=default_arm)
    fields = {"repo": repo, "issue": issue,
              "acted": bool(outcome.get("acted")),
              "reason": outcome.get("reason", "")}
    head = f"watch open: {repo} #{issue}"
    if outcome.get("acted"):
        path = watch.state_path(ctx)
        state, problem = watch.load_state(path)
        if problem:
            return watch._refusal(
                ctx, [f"watch open: {problem} The PR "
                      f"stands opened and armed as "
                      f"#{outcome['pr']}; its watcher "
                      "registration did not stand."],
                "bad-state")
        watchverdict.register(
            state, repo, int(outcome["pr"]), "watch-open")
        watch.save_state(path, state)
        sink = str(getattr(ctx.args, "sink", "") or "")
        if events and sink:
            watch.append_events(Path(sink).expanduser(), events)
        fields.update({"pr": outcome["pr"],
                       "url": outcome.get("url", ""),
                       "form": outcome.get("form", ""),
                       "claim": outcome.get("claim", ""),
                       "registered": "watch-open"})
        ctx.out.line(
            f"{head} — opened as PR #{outcome['pr']}: "
            f"the claim {outcome.get('claim', '')} in "
            f"the board's {outcome.get('form', '')} "
            "form, the body composed with its closing "
            "pair, auto-merge armed and read back, "
            "and the PR registered with the watcher "
            "(watch-open).")
        return "PASS", fields
    reason = outcome.get("reason", "")
    if reason in _REFUSALS:
        ctx.out.line(
            f"{head} — refused ({reason}): "
            f"{outcome.get('ground', '')}")
        if outcome.get("holder"):
            fields["holder"] = outcome["holder"]
        return "PASS", fields
    if reason == "arm-failed":
        fields["pr"] = outcome.get("pr", 0)
        ctx.out.line(
            f"{head} — the PR stands created as "
            f"#{outcome.get('pr', '')} but its arming "
            f"failed: {outcome.get('error', '')}. The "
            "opening does not return success standing "
            "unarmed; the PR is named here and on the "
            "board for a hand to arm or close.")
        return "FAIL", fields
    ctx.out.line(
        f"{head} — the act could not read its ground "
        f"or create ({reason}): "
        f"{outcome.get('error', '')}. Nothing stands "
        "opened.")
    return "FAIL", fields
