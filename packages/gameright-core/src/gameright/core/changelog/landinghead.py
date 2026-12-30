from __future__ import annotations
from dataclasses import replace
from ..changelogpool import Entry
from .changeset import ChangeSet
from .weeklyderived import order_by_landing


def _working_form(entry: Entry) -> Entry:
    """An entry as it rode in its change before any assignment:
    the versionless working name over the entry's own parse —
    the rename to its label is the only delta the assignment
    ever makes, so the recomputation plans over this form and
    the entry's prose and bump are the working entry's own,
    byte-identical by construction."""
    if entry.unlabelled:
        return entry
    return replace(entry, name=f"next-{entry.slug}.md", label=None)


def _landing_subjects(cs: ChangeSet) -> list[Entry]:
    """Every subject the merge act would number on the change's
    landing tree, each once, in the one ordering (issue
    #2129): the base pool's
    standing working entries and the change's own added entries
    in working form, keyed by working name. A standing entry
    the act renamed stands in the change set under its numbered
    name, and its working form is the base subject itself, not
    a second subject — the act numbers each standing working
    entry once, so a recomputation that lists it twice chains
    a phantom step off the duplicate and judges every later
    subject against a count one too high (GR #2325, priced on
    the specimen's own arrangement: the pool entry's slug
    sorting before the change's own)."""
    by_name: dict[str, Entry] = {}
    for entry in cs.base_pending:
        if entry.unlabelled:
            by_name[entry.name] = entry
    for entry in cs.touched:
        if entry.name in cs.added_names:
            working = _working_form(entry)
            by_name.setdefault(working.name, working)
    # Base subjects order by the gather's landing indices;
    # the change's own entries are undatable from the base
    # walk and stand in the tail in filename order — the
    # order the merge act's walk over the landing head reads
    # them in, a branch's adds standing on the merge-up's
    # second-parent side.
    return order_by_landing(list(by_name.values()), cs.base_landing)


def _landing_head_problems(
    cs: ChangeSet, entry: Entry
) -> list[str] | None:
    """Judge one carried weekly label at the change's landing
    head (GR #2306), or None to stand down.

    The landing head is the one head whose carried number is
    the machinery's own output rather than an allocation made
    in-branch: the head contains the base ref's tip (the
    gather's ``head_contains_base``), the base chain it stands
    on is the chain the check reads, and the assignment was
    performed on the head's own tree by the merge act
    (``doc changelog land --merged`` on the landing head's
    tree, which reads the tree itself and checks no branch) —
    the form a work change merged up to its base and landed in
    its own course takes (DD #3015). The verdict is the pool
    assignment's own standard, a recomputation: the landing
    planner (``plan_landing``, the merge act's own derivation)
    re-runs over the base chain as gathered, with every subject
    the act would number on that tree (``_landing_subjects`` —
    each working entry once, in the one ordering) — and the step it
    computes for this entry is the assignment the entry must
    carry. The step naming the entry's carried name exactly
    judges the label lawful, and nothing stands on the verdict
    for it, as nothing stands for a conforming working entry.

    A step naming any other name is a label the base chain's
    movement has overtaken — a landing that slipped in between
    took the count before the head was merged up over it — or
    a number set by hand at the serializing point: refused
    with the expected assignment named, the refusal carrying
    the cure (the working name restored — the assignment is
    then the machinery's at the merge, DD #3131, never an act
    a seat runs on the head's tree). A planner problem naming
    this entry (its assignment name already pending at the
    base) is the verdict's own and stands in the planner's
    words. The shape stands down — None, and the standing form
    refusal speaks — when the epoch was not gathered (the
    gather's own epoch problem names the broken declaration)
    or the planner computes no step and names no problem for
    the entry, a state the planner's weekly path does not
    produce.
    """
    if cs.epoch is None:
        return None
    from ..changelogland import plan_landing

    own = _working_form(entry)
    plan = plan_landing(
        cs.base, cs.base_pending, _landing_subjects(cs),
        mode="weekly", epoch=cs.epoch, today=cs.today,
    )
    problems = [
        p for p in plan.problems if p.startswith(f"{own.name}:")
    ]
    step = next(
        (s for s in plan.steps if s.old_name == own.name), None
    )
    if step is None:
        return problems if problems else None
    if step.new_name == entry.name:
        return []
    return problems + [
        f"{entry.name}: this change stands at its landing head "
        f"— its head contains the base ref's tip — so the count "
        f"it carries is judged by recomputation over the base "
        f"chain, and the landing planner over that chain assigns "
        f"{step.new_name}: the carried label is not the "
        "machinery's over the standing base (a landing that "
        "slipped in between took the count, or the number was "
        f"set by hand). Return the entry to its working name "
        f"next-{entry.slug}.md: the assignment is then the "
        "machinery's at the merge (DD #3131) — the landing "
        "course runs the merge act on the merged tree — "
        "verified here by recomputation, never a hand-carried "
        "number and never an act a seat runs on the head's "
        "tree"
    ]


def _landing_head_unnumbered(
    cs: ChangeSet, positions: dict | None = None,
) -> list[str] | None:
    """Judge a landing head's still-unnumbered subjects
    (DD #3131), or None to stand down.

    An unnumbered entry at a head containing the base
    ref's tip is the expected state, not a landing
    unperformed: the assignment stands at the merge —
    the landing course runs the merge act on the
    merged tree as the landing's second half, and
    landings no consumer drives take it from the
    post-merge leg — so no head needs its number
    before it merges, and no seat runs an act on the
    head's tree to put one there. (The refusal this
    replaces, DD #3095 slice 1, priced the silence of
    an unnumbered subject at the tip in the form
    standing then, when the landing head's own course
    was where the assignment was performed; DD #3131
    moved the performance to the merge, and the
    expectation moved with it.)

    The judgment that stands is the recomputation:
    the check re-runs the landing planner over the
    base chain (``_landing_subjects`` — the base
    pool's standing working entries and the change's
    own added entries, each once, in the one ordering)
    and judges each subject against the number the
    merge act will assign — recorded on the verdict
    as the subject's position-to-be, the handler's
    print naming it the label the landing assigns if
    the chain stands as read. A planner problem
    naming the subject is the verdict's own and
    stands in the planner's words: it names an
    assignment the merge act itself would refuse,
    and the check names it at the head rather than
    letting the merge meet it first. The shape stands
    down — None — when the epoch was not gathered
    (the gather's own epoch problem names the broken
    declaration); a subject the planner computes no
    step and names no problem for stands down on its
    own, a state the planner's weekly path does not
    produce.
    """
    if cs.epoch is None:
        return None
    from ..changelogland import plan_landing

    standing = {
        entry.name for entry in cs.pending if entry.unlabelled
    }
    subjects = [
        s for s in _landing_subjects(cs) if s.name in standing
    ]
    if not subjects:
        return []
    plan = plan_landing(
        cs.base, cs.base_pending, _landing_subjects(cs),
        mode="weekly", epoch=cs.epoch, today=cs.today,
    )
    problems: list[str] = []
    for subject in subjects:
        named = [
            p for p in plan.problems
            if p.startswith(f"{subject.name}:")
        ]
        if named:
            problems.extend(named)
            continue
        step = next(
            (s for s in plan.steps if s.old_name == subject.name),
            None,
        )
        if step is None:
            continue
        if positions is not None:
            positions[subject.name] = step.label
    return problems

