from __future__ import annotations
from ..changelogpool import Entry
from .changeset import ChangeSet, Verdict
from .landinghead import _landing_subjects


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
