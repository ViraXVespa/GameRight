from __future__ import annotations
from .vocabulary import BoardPlan, JOURNAL_FLAG_FORMS, flag_key
from .reconcile import flag_record, flag_standing, reconcile_record


def apply_plan(plan: BoardPlan, hand, *,
               journal_forms: frozenset = JOURNAL_FLAG_FORMS,
               face_exceptions: frozenset = frozenset()) -> list[str]:
    """Apply a plan through a board hand — an object with
    ``remove_label(repo, number, label)`` and ``comment(repo,
    number, body)``. The reconcile set is acted; flags are
    posted unless their fingerprint already stands on the
    face. A flag whose form stands in ``journal_forms`` is
    not posted: the journal carries it (issue #1368 — the
    grouping forms, and issue #1413's filing form, by
    default), and the act reports it as carried. A
    journal-carried flag named in
    ``face_exceptions`` (flag keys, in flag_key's form) is
    the human exception: it posts once under the fingerprint
    discipline and stands. A caller that journals nothing
    passes an empty ``journal_forms`` and the faces carry
    every flag, as they did before the move. Returns the
    acts' report lines."""
    lines: list[str] = []
    for act in plan.reconcile:
        hand.remove_label(act.issue.repo, act.issue.number, "blocked")
        hand.comment(act.issue.repo, act.issue.number, reconcile_record(act))
        lines.append(f"applied: {act.issue.ref} — `blocked` removed, the act recorded on its face")
    for flag in plan.flags:
        if flag.form in journal_forms and flag_key(flag) not in face_exceptions:
            lines.append(f"flag carried by the journal: {flag.issue.ref} "
                         f"[{flag.form}] — its episode stands in the "
                         "journal, not on this face")
            continue
        if flag_standing(flag.issue, flag):
            lines.append(f"flag already standing: {flag.issue.ref} [{flag.form}]")
            continue
        hand.comment(flag.issue.repo, flag.issue.number, flag_record(flag))
        if flag.form in journal_forms:
            lines.append(f"flag posted (the human exception): "
                         f"{flag.issue.ref} [{flag.form}]")
        else:
            lines.append(f"flag posted: {flag.issue.ref} [{flag.form}]")
    return lines
