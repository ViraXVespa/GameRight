from __future__ import annotations
import time
from dataclasses import dataclass, field
from gameright.core.found import Found
from .targets import FAILED, RegenTarget, fire_key, plan_fires, read_pr_fact
from .outcome import RegenOutcome, outcome_event
from .actuate import _default_render, _subprocess_git, actuate


@dataclass
class RegenRun:
    """One run's reading: the report lines, the outcome
    events appended (under --apply), the fires that stood
    due, and the cursor the next run reads from."""

    found: Found
    outcomes: list = field(default_factory=list)
    next_state: dict = field(default_factory=dict)


def run_regen(journal, targets: dict[str, RegenTarget],
              state: dict, *, apply: bool,
              now: float | None = None,
              pr_reader=read_pr_fact, render=_default_render,
              git=_subprocess_git, actuate_fn=None) -> RegenRun:
    """One run of the trigger: read the journal forward
    from the state's cursor, derive the fires, and — under
    apply — resolve each live, fire the act on its
    target's managed checkout, and append its outcome.
    A report run fires nothing and advances nothing.

    A torn read refuses the run whole (the staffing
    evaluation's precedent: a read carrying dead letters
    manufactures gaps, so the run names it and derives
    nothing). An applied run's state advances past every
    event it read, its outcomes appended before the state
    is written — a state lost behind its outcomes
    re-derives their stand-downs from the journal itself.
    """
    now = time.time() if now is None else now
    last_seq = int(state.get("last_seq", 0) or 0)
    read = journal.read(from_seq=last_seq + 1, limit=None)
    if read.dead_letters:
        return RegenRun(Found(
            lines=[f"the journal read carries "
                   f"{len(read.dead_letters)} dead letter(s) — "
                   "a torn read refuses the run rather than "
                   "manufacturing a gap in the fires"],
            status="FAIL",
            fields={"ok": False,
                    "dead_letters": len(read.dead_letters)}),
            next_state=dict(state))
    events = list(read.events)
    head_seq = events[-1][0] if events else last_seq
    fires, outcomes = plan_fires(events, targets)
    lines: list[str] = []
    for key in sorted(outcomes):
        lines.append(f"{key}: an outcome already stands "
                     f"({outcomes[key].type}) — the fire "
                     "stands down")
    if not apply:
        for fire in fires:
            lines.append(
                f"{fire_key(fire.repo, fire.pr)}: merge "
                f"standing due (journal seq {fire.seq}) — "
                "a report run fires nothing")
        lines.append(f"merge regeneration: {len(fires)} "
                     f"fire(s) due, {len(outcomes)} already "
                     "standing, cursor at seq "
                     f"{last_seq} (report only)")
        return RegenRun(Found(
            lines=lines, status="PASS",
            fields={"due": len(fires), "standing": len(outcomes),
                    "applied": False, "appended": 0}),
            next_state=dict(state))
    appended: list[RegenOutcome] = []
    for fire in fires:
        target = targets[fire.repo]
        fact = pr_reader(fire.repo, fire.pr)
        if fact is None:
            outcome = RegenOutcome(
                FAILED,
                f"the live read of {fire.repo}#{fire.pr} "
                "could not be taken — the fire is consumed "
                "with its failure standing here, and the "
                "cure is a hand render or the next merge's "
                "fire, which re-derives the whole tree")
        elif not fact.merged:
            outcome = RegenOutcome(
                FAILED,
                f"the journal carries {fire.repo}#{fire.pr} "
                "merged and its live record shows it "
                "unmerged — the reconciler's correction is "
                "that divergence's cure; this fire renders "
                "nothing over a merge that does not stand",
                merge_sha=fact.merge_sha)
        elif fact.base not in target.branches:
            lines.append(
                f"{fire_key(fire.repo, fire.pr)}: merged "
                f"into {fact.base or 'an unnamed branch'} — "
                "not a configured target branch "
                f"({', '.join(target.branches)}); no fire, "
                "no event")
            continue
        else:
            try:
                outcome = (actuate_fn or actuate)(
                    target, fire, fact, render=render, git=git)
            except Exception as exc:  # the act's own defect
                outcome = RegenOutcome(
                    FAILED,
                    f"the act itself failed: {exc} — the "
                    "failure stands here rather than passing "
                    "as a silent skip",
                    branch=fact.base, merge_sha=fact.merge_sha)
        event = outcome_event(fire, outcome, now)
        result = journal.append(event)
        appended.append(outcome)
        lines.append(
            f"{fire_key(fire.repo, fire.pr)}: {outcome.kind} "
            f"— {outcome.detail}"
            + ("" if result.inserted else
               " (the journal already carried this outcome)"))
    lines.append(f"merge regeneration: {len(fires)} fire(s) "
                 f"due, {len(appended)} outcome(s) appended, "
                 f"cursor to seq {head_seq}")
    failed = sum(1 for o in appended if o.kind == FAILED)
    next_state = dict(state)
    next_state["last_seq"] = head_seq
    return RegenRun(Found(
        lines=lines, status="FAIL" if failed else "PASS",
        fields={"due": len(fires), "standing": len(outcomes),
                "applied": True, "appended": len(appended),
                "failed": failed}),
        outcomes=appended, next_state=next_state)
