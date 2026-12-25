from __future__ import annotations
import math
from datetime import date
from .model import Item, Roadmap


def milestone_state(items: list[Item]) -> str:
    """The derived state: DD's rule — a milestone's state counts done
    pieces, with started pieces (in-progress, pending-verification)
    moving it toward done but never into it. The audited step sits
    between: a milestone with items but nothing started has been
    broken down (audited); one with no items at all is still just
    planned."""
    if items and all(it.status == "done" for it in items):
        return "done"
    if any(it.status != "planned" for it in items):
        return "in-progress"
    if items:
        return "audited"
    return "planned"


def _counts(items: list[Item]) -> tuple[int, int]:
    return sum(1 for it in items if it.status == "done"), len(items)


def item_weight(it: Item) -> float:
    """One item's weight in the pace math. Every item weighs 1
    today; difficulty/work ratings (Vira's named future refinement,
    possibly carried on GitHub issues — see #119) land by changing
    this one function, nothing else."""
    return 1.0


def _group_state(rm: Roadmap, items: list[Item]) -> str:
    """A group's derived state over the items that currently count:
    before the stretch phase, a group's stretch items are set aside
    (a group with nothing else reads **stretch**); in the stretch
    phase every item counts."""
    if not rm.stretch_phase():
        counted = [it for it in items if not rm.is_stretch(it)]
        if items and not counted:
            return "stretch"
        return milestone_state(counted)
    return milestone_state(items)


def _group_counts(rm: Roadmap, items: list[Item]) -> tuple[int, int]:
    """(done, total) for one group over the items that count."""
    if rm.stretch_phase():
        return _counts(items)
    return _counts([it for it in items if not rm.is_stretch(it)])


def _fmt_weight(w: float) -> str:
    return str(int(w)) if float(w).is_integer() else f"{w:.1f}"


def pace_lines(rm: Roadmap, today: date) -> list[str]:
    """The pace read for a roadmap, as of ``today`` — always an
    estimate, and labelled one. Empty when the roadmap carries no
    dates at all. Counts the items that count (the plan, or stretch
    work in the stretch phase) by weight through ``item_weight``."""
    if not rm.start and not rm.deadline:
        return []
    counted = rm.counted_items()
    total_w = sum(item_weight(it) for it in counted)
    done_w = sum(item_weight(it) for it in counted if it.status == "done")
    open_w = total_w - done_w
    start = date.fromisoformat(rm.start) if rm.start else None
    deadline = date.fromisoformat(rm.deadline) if rm.deadline else None
    lines: list[str] = []
    if deadline is not None and start is None:
        days = (deadline - today).days
        if open_w <= 0:
            lines.append(
                f"Deadline {rm.deadline}: every counted piece is done."
            )
        elif days > 0:
            lines.append(
                f"Deadline {rm.deadline}: {days} day(s) left, "
                f"{_fmt_weight(open_w)} piece(s) still open — landing "
                f"on time takes ~{_fmt_weight(open_w / days)} piece(s) "
                "a day from here. (Estimate.)"
            )
        elif days == 0:
            lines.append(
                f"Deadline {rm.deadline} is today, with "
                f"{_fmt_weight(open_w)} piece(s) still open. (Estimate.)"
            )
        else:
            lines.append(
                f"Deadline {rm.deadline} passed {-days} day(s) ago, "
                f"with {_fmt_weight(open_w)} piece(s) still open. "
                "(Estimate.)"
            )
        return lines
    assert start is not None
    elapsed = (today - start).days
    if elapsed < 0:
        return [
            f"The period starts {rm.start}; no pace can be read yet."
        ]
    if deadline is not None and deadline <= start:
        return [
            f"The deadline ({rm.deadline}) is not after the start "
            f"({rm.start}); no pace can be read."
        ]
    if open_w <= 0:
        lines.append(
            f"Every counted piece is done ({_fmt_weight(done_w)} of "
            f"{_fmt_weight(total_w)})."
        )
    elif elapsed == 0 or done_w <= 0:
        lines.append(
            "No pace yet: nothing has completed since "
            f"{rm.start}, so no completion date can be estimated."
        )
    else:
        rate = done_w / elapsed
        # The epsilon keeps an exactly-on-rate projection (5 pieces
        # at 1/3 a day = exactly 15 days) from floating-point dust
        # rounding it up to 16.
        eta_ordinal = today.toordinal() + math.ceil(open_w / rate - 1e-9)
        eta_date = date.fromordinal(eta_ordinal).isoformat()
        if deadline is not None:
            period = (deadline - start).days
            expected = total_w * min(elapsed, period) / period
            delta = done_w - expected
            if round(delta) == 0:
                verdict = (
                    f"the schedule expects ~{_fmt_weight(round(expected))} "
                    "by now — on pace"
                )
            elif delta > 0:
                verdict = (
                    f"the schedule expects ~{_fmt_weight(round(expected))} "
                    f"by now — ahead by ~{_fmt_weight(round(delta))} piece(s)"
                )
            else:
                verdict = (
                    f"the schedule expects ~{_fmt_weight(round(expected))} "
                    f"by now — behind by ~{_fmt_weight(round(-delta))} piece(s)"
                )
            lines.append(
                f"As of {today.isoformat()}: {_fmt_weight(done_w)} of "
                f"{_fmt_weight(total_w)} pieces done; {verdict}. At the "
                f"current rate (~{rate:.2f} pieces a day) the remaining "
                f"work lands around {eta_date}."
            )
        else:
            lines.append(
                f"As of {today.isoformat()}: {_fmt_weight(done_w)} of "
                f"{_fmt_weight(total_w)} pieces done in {elapsed} day(s) "
                f"(~{rate:.2f} pieces a day); at that rate the remaining "
                f"work lands around {eta_date}. No deadline is set, so "
                "there is no schedule to be ahead of or behind."
            )
    if deadline is not None and open_w > 0 and today > deadline:
        lines.append(
            f"The deadline ({rm.deadline}) has passed with "
            f"{_fmt_weight(open_w)} piece(s) still open."
        )
    lines.append(
        "A fussy estimation: it counts pieces, not difficulty."
    )
    return lines
