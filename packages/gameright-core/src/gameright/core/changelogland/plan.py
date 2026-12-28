from __future__ import annotations
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from ..changelog import (
    UNRELEASED_REL,
    _base_pool,
    _git_text,
    base_from,
    check_changeset,
    expected_label,
    gather_changeset,
    git_tags,
    parse_diff,
)
from ..changelogpool import Entry, EntryError, Version, load_entries, next_version, read_mode


@dataclass(frozen=True)
class LandingStep:
    """One entry's landing outcome: its name before and after,
    and which of the step's two acts it is — an assignment (the
    entry carried no number, or, in a labelled repo, a
    provisional label the machinery treats as unassigned) or a
    correction (its claimed number was taken). An entry whose
    name already stands is no step."""

    old_name: str
    new_name: str
    label: Version
    kind: str  # "assign" | "correct"


@dataclass
class LandingPlan:
    steps: list[LandingStep]
    standing: int  # added entries whose names already stand
    problems: list[str]


def plan_landing(
    base: Version,
    base_pending: list[Entry],
    added: list[Entry],
    mode: str = "sequential",
    *,
    epoch: date | None = None,
    today: date | None = None,
) -> LandingPlan:
    """Plan one landing against a chain read from a base ref.

    ``added`` is the change set's own new entries, in the
    order their counts are assigned (under the weekly mode,
    the one landing ordering of issue #2129 — the shared
    ``order_by_landing``; the other modes' callers pass them
    in filename order); each is
    folded into the standing chain as its step is computed, so
    two entries landing together chain off each other exactly as
    they will stand. Pure: names and labels only, no tree — the
    weekly mode's landing date is the caller's to pass (``today``,
    defaulting to the date the plan is computed on), and its
    epoch the repo's declaration, read by the caller.

    The mode states what a rename is: under the sequential
    mode a labelled entry's name is a claim, so a taken one is
    corrected; under the labelled mode (issue #761) the carried
    label is provisional — treated as unassigned — so the same
    rename is the assignment itself. The weekly mode (issue
    #1994) stands with labelled: a carried label is provisional,
    and the assignment is the calendar's — the landing week's
    next count. A ``reset:`` declaration under the weekly mode
    is a problem the plan names: the scheme carries none. The
    pooled mode (issue #2128) is not a chain at all: its plan
    is the pool assignment, computed by ``_plan_pooled``.
    """
    if mode == "pooled":
        return _plan_pooled(base, base_pending, added)
    steps: list[LandingStep] = []
    standing = 0
    problems: list[str] = []
    chain = list(base_pending)
    taken = {entry.name for entry in chain}
    for entry in added:
        if mode == "weekly" and entry.reset is not None:
            problems.append(
                f"{entry.name}: the weekly scheme carries no "
                "reset declarations — its line restarts by a new "
                "epoch declared in changelog/epoch, never by an "
                "entry"
            )
            continue
        want = expected_label(
            base, chain, entry, mode=mode, epoch=epoch, today=today
        )
        new_name = f"{want}-{entry.slug}.md"
        if entry.unlabelled:
            kind = "assign"
        elif entry.label != want:
            kind = "assign" if mode in ("labelled", "weekly") else "correct"
        else:
            standing += 1
            chain.append(entry)
            continue
        if new_name in taken:
            problems.append(
                f"{entry.name}: its landing name {new_name} is already "
                "pending at the base — two entries cannot take one "
                "chain step; the later one renames its slug"
            )
            continue
        steps.append(LandingStep(entry.name, new_name, want, kind))
        taken.add(new_name)
        chain.append(replace(entry, name=new_name, label=want))
    return LandingPlan(steps, standing, problems)


def _plan_pooled(
    base: Version,
    base_pending: list[Entry],
    added: list[Entry],
) -> LandingPlan:
    """Plan a pooled pool's assignment (issue #2128).

    The pooled derivation names one version for the whole pool:
    the base raised by the largest bump standing in it — a
    declared reset wins outright, as ``next_version`` reads it —
    computed over the pool as it will stand, the base pool plus
    the subjects. Every subject takes that one name: an
    unlabelled subject is assigned it; a subject already naming
    it stands; a subject naming any other version is assigned
    over its stale copy — under pooled a carried name is a copy
    of a derivation, and the recomputation replaces the copy,
    never chains from it. There are no chain steps: two
    subjects take the same version, told apart by their slugs,
    and a subject whose assignment name a standing entry
    already holds is a problem the plan names, as the chain
    planner names its collisions.
    """
    steps: list[LandingStep] = []
    standing = 0
    problems: list[str] = []
    derived = next_version(base, [*base_pending, *added])
    taken = {entry.name for entry in base_pending}
    for entry in added:
        if derived is None:
            # No subject can be assigned: the pool as it will
            # stand derives no version (it carries no bump the
            # arithmetic reads — unreachable for parsed entries,
            # whose bump is required, and stated rather than
            # defaulted if the shape ever changes).
            problems.append(
                f"{entry.name}: the pool as it will stand derives "
                "no version, so the assignment names nothing for it"
            )
            continue
        new_name = f"{derived}-{entry.slug}.md"
        if entry.name == new_name:
            standing += 1
            continue
        if new_name in taken:
            problems.append(
                f"{entry.name}: its assignment name {new_name} is "
                "already pending at the base — two entries cannot "
                "take one name; the later one renames its slug"
            )
            continue
        steps.append(LandingStep(entry.name, new_name, derived, "assign"))
        taken.add(new_name)
    return LandingPlan(steps, standing, problems)


def _added_entry_names(root: Path, base_ref: str) -> set[str] | None:
    """The entry filenames a branch adds against its base ref,
    from the three-dot diff the change check judges by. None when
    git cannot read the range — an unreadable range must not
    stand in as an empty change set."""
    diff = _git_text(root, "diff", "--name-status", f"{base_ref}...HEAD")
    if diff is None:
        return None
    return {
        path.rsplit("/", 1)[-1]
        for status, path in parse_diff(diff)
        if status == "A"
        and path.startswith(UNRELEASED_REL + "/")
        and path.endswith(".md")
    }
