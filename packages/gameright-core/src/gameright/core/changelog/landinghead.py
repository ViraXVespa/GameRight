from __future__ import annotations
from dataclasses import replace
from ..changelogpool import Entry
from .changeset import ChangeSet, Verdict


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
    landing tree, each once, in filename order: the base pool's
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
    return [by_name[name] for name in sorted(by_name)]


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
    each working entry once, in filename order) — and the step it
    computes for this entry is the assignment the entry must
    carry. The step naming the entry's carried name exactly
    judges the label lawful, and nothing stands on the verdict
    for it, as nothing stands for a conforming working entry.

    A step naming any other name is a label the base chain's
    movement has overtaken — a landing that slipped in between
    took the count before the head was merged up over it — or
    a number set by hand at the serializing point: refused
    with the expected assignment named, the refusal carrying
    the cure (the working name restored, the act re-run on the
    landing head's tree). A planner problem naming this entry
    (its assignment name already pending at the base) is the
    verdict's own and stands in the planner's words. The shape
    stands down — None, and the standing form refusal speaks —
    when the epoch was not gathered (the gather's own epoch
    problem names the broken declaration) or the planner
    computes no step and names no problem for the entry, a
    state the planner's weekly path does not produce.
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
        f"next-{entry.slug}.md and re-run the landing act "
        "(doc changelog land --merged) on the landing head's "
        "tree: the assignment is the machinery's output, "
        "verified here by recomputation, never a hand-carried "
        "number"
    ]


def _landing_head_renames(
    cs: ChangeSet, problems: list[str]
) -> dict[str, Entry] | Verdict | None:
    """Claim a landing head's pool renames (GR #2325), or the
    Verdict that refuses one, or None to stand down.

    The removal side of the landing-head shape. The merge act
    numbers the whole pool on the landing head's tree — the
    base pool's standing working entries beside the change's
    own — so a work change landing there carries a standing
    entry's working name in its change set as a removal, and
    its numbered name as an addition. No standing form claimed
    that removal: the targeted renumber and the re-form speak
    for labelled entries, and the pool assignment certifies an
    assignment-only diff, which a work change is not — so the
    set fell to the invalid verdict before the landing-head
    recomputation was ever reached (DD #3015's specimen: one
    standing working entry in the pool, its rename unclaimed).

    The claim is the entry shape's own recomputation, read for
    the removed side: the landing planner re-runs over the
    base chain with the act's subjects (``_landing_subjects``),
    and a removed working entry whose computed rename target
    stands in the change set byte-exact is claimed — the pair
    stands in the returned renames, as a slug rename's pair
    stands, and nothing stands on the verdict for it. A removal
    the planner does not compute is refused with the expected
    assignment named and the standing cure carried: a rename
    standing under another number (a landing slipped in
    between, a number set by hand), a deletion standing where
    the act's rename belongs, a rename whose bytes moved under
    it. A planner problem naming a removed entry is the
    verdict's own, in the planner's words.

    The shape stands down — None, and the standing forms
    speak — off the weekly derivation, off a landing head,
    without the gathered epoch (the gather's own epoch problem
    names the broken declaration), with no unlabelled removal
    to judge, or when the planner computes no step and names
    no problem for a removed entry, a state the planner's
    weekly path does not produce. Labelled removals are never
    this shape's: they stand for the forms that already speak
    for them, and a set the pool assignment certifies whole is
    judged by that verdict first (the caller tries it before
    this claim), so its outline stands as it stood.
    """
    if cs.derivation != "weekly" or not cs.head_contains_base:
        return None
    if cs.epoch is None:
        return None
    removed = [e for e in cs.removed if e.unlabelled]
    if not removed:
        return None
    from ..changelogland import plan_landing

    plan = plan_landing(
        cs.base, cs.base_pending, _landing_subjects(cs),
        mode="weekly", epoch=cs.epoch, today=cs.today,
    )

    def step_for(old: Entry):
        return next(
            (s for s in plan.steps if s.old_name == old.name), None
        )

    def named_for(old: Entry) -> list[str]:
        return [
            p for p in plan.problems if p.startswith(f"{old.name}:")
        ]

    if any(
        step_for(old) is None and not named_for(old)
        for old in removed
    ):
        return None
    renames: dict[str, Entry] = {}
    refused: list[str] = []
    for old in removed:
        named = named_for(old)
        if named:
            refused.extend(named)
            continue
        step = step_for(old)
        if step is None:
            return None  # unreachable: the stand-down above
        target = step.new_name
        if target in cs.added_names:
            before = cs.base_entry_texts.get(old.name)
            after = cs.pending_entry_texts.get(target)
            if before is None or after is None:
                refused.append(
                    f"{old.name}: the rename to {target} cannot "
                    "be certified byte-exact — one side's text "
                    "could not be read; an assignment is "
                    "certified on the entries' bytes, never on "
                    "their names alone"
                )
            elif before != after:
                refused.append(
                    f"{old.name}: its contents changed under "
                    f"the rename to {target} — an assignment "
                    "renames an entry, it never edits one; "
                    "the prose and bump stand byte-identical"
                )
            else:
                renames[target] = old
            continue
        carried = next(
            (
                e for e in cs.touched
                if e.name in cs.added_names and e.slug == old.slug
            ),
            None,
        )
        if carried is not None:
            refused.append(
                f"{old.name}: this change stands at its landing "
                "head — its head contains the base ref's tip — "
                "so the rename it carries for this standing "
                "entry is judged by recomputation over the base "
                "chain, and the landing planner over that chain "
                f"assigns {target}: the rename it carries "
                f"({carried.name}) is not the machinery's over "
                "the standing base (a landing that slipped in "
                "between took the count, or the number was set "
                f"by hand). Rename {carried.name} back to its "
                f"working name {old.name} and re-run the "
                "landing act (doc changelog land --merged) on "
                "the landing head's tree: the assignment is the "
                "machinery's output, verified here by "
                "recomputation, never a hand-carried number"
            )
        else:
            refused.append(
                f"{old.name}: this change stands at its landing "
                "head, and the landing planner over the base "
                f"chain assigns {target} to this standing "
                "entry — the merge act numbers the standing "
                "pool whole on the landing head's tree, so a "
                "change landing there carries the entry's "
                "rename, never its deletion. Restore "
                f"{old.name} standing in the pool and re-run "
                "the landing act (doc changelog land "
                "--merged) on the landing head's tree, which "
                "renames it as the recomputation assigns"
            )
    if refused:
        problems.extend(refused)
        return Verdict(False, "invalid", problems)
    return renames
