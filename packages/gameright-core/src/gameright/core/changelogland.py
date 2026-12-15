"""The changelog landing step: assignment at landing (issue #655).

The sequential label is an auto-increment assignment only (the
Author's ruling, 2026-12-14): the number is the machinery's to
give at landing, not a claim an authoring desk makes. An entry
in flight carries its bump and prose under the versionless
working name ``next-<slug>.md``; when its change is about to
merge, this step — run on the branch's clean checkout, against
the live base ref — assigns the chain's next number, computed
from the chain standing at that moment: the only moment the
chain's tail is certainly known. Authoring never claims a
number, so there is never anything to collide.

Names already claimed are the transition's second half: an
in-flight entry whose label the chain's movement has taken is
verified against the live chain here and corrected — renamed
on the branch, mechanically, its prose and bump byte-identical
— before the merge, not by a human after a red merged head.
The correction is a rename of a unique-claim token: an entry
filename in the unreleased pool carries no content, so the
rename touches nothing but the name.

Placement: the changelog family owns derivation
(``gameright.core.changelogpool`` / ``changelog``); this module
is derivation's consumer at merge time — the one step that
writes to a branch, and it writes only entry filenames, as a
single commit whose whole content the step's own output names.
It judges nothing else about the change set: the change check
keeps its authority, and this step re-runs that check's naming
verdict over the post-assignment state before it writes, so a
landing never commits an assignment the check would refuse.

The step is sequential's machinery. A pooled pool derives one
version for every entry, so its names cannot collide and there
is nothing to assign: landing in a pooled repo is refused
plainly, naming why.

The step also serves the version-labelled shape (issue #761):
a repo whose standing convention names every entry for a
version label — the entry's own landing position in the
version line — but whose labels are this step's assignments,
never authoring claims. An entry in flight there carries the
working name or a provisional label the machinery treats as
unassigned; this step assigns the next label in the repo's own
line, derived from the standing entries at the base ref,
auto-increment only, and renames the entry as the landing's
act. The rename of a provisional label is an assignment, not
a correction: the label was never the author's to get wrong.
That is the same doctrine on the second changelog shape — a
landing-order fact is derived at landing, never hand-carried —
and it ends the renumbering chain a version-labelled repo
otherwise pays, one rename per landing that moves ahead of it.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from .changelog import (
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
from .changelogpool import Entry, EntryError, Version, load_entries, read_mode
from .found import _git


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
) -> LandingPlan:
    """Plan one landing against a chain read from a base ref.

    ``added`` is the change set's own new entries (in landing
    order — the caller passes them in filename order); each is
    folded into the standing chain as its step is computed, so
    two entries landing together chain off each other exactly as
    they will stand. Pure: names and labels only, no tree.

    The mode denominates what a rename is: under the sequential
    mode a labelled entry's name is a claim, so a taken one is
    corrected; under the labelled mode (issue #761) the carried
    label is provisional — treated as unassigned — so the same
    rename is the assignment itself.
    """
    steps: list[LandingStep] = []
    standing = 0
    problems: list[str] = []
    chain = list(base_pending)
    taken = {entry.name for entry in chain}
    for entry in added:
        want = expected_label(base, chain, entry)
        new_name = f"{want}-{entry.slug}.md"
        if entry.unlabelled:
            kind = "assign"
        elif entry.label != want:
            kind = "assign" if mode == "labelled" else "correct"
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


@dataclass
class LandingOutcome:
    plan: LandingPlan
    committed: bool
    dry_run: bool


def land(
    root: Path, base_ref: str, *, dry_run: bool = False
) -> LandingOutcome:
    """Run the landing step on the branch checked out at ``root``.

    Reads the live chain from ``base_ref`` (the ref the change
    check judges against — ``origin/main`` in the landing loop),
    plans the branch's own entries against it, verifies the plan
    by re-judging the post-assignment change set with the change
    check itself, then — unless ``dry_run`` — performs the
    renames and commits them as one mechanical commit. Raises
    EntryError, naming the refusal, when there is nothing sound
    to land: an unreadable base, a pooled repo, a malformed pool,
    a plan the check refuses, or a tree that is not the clean
    branch checkout the step contracts for.
    """
    unreleased = root / UNRELEASED_REL
    derivation, mode_problem = read_mode(unreleased.parent)
    if mode_problem:
        raise EntryError(mode_problem)
    if derivation == "pooled":
        raise EntryError(
            "landing assigns sequential chain numbers; this repo "
            "derives pooled — every entry names the one derived "
            "version, so its names cannot collide and there is "
            "nothing to assign"
        )
    _base_names, base_entries, base_text, base_problems = _base_pool(
        root, base_ref
    )
    if base_problems:
        raise EntryError("; ".join(base_problems))
    base, _source = base_from(git_tags(root), base_text)
    entries, problems = load_entries(unreleased, derivation)
    if problems:
        raise EntryError("; ".join(problems))
    added_names = _added_entry_names(root, base_ref)
    if added_names is None:
        raise EntryError(
            f"git could not read the range {base_ref}...HEAD in {root}."
        )
    by_name = {entry.name: entry for entry in entries}
    added = [
        by_name[name] for name in sorted(added_names) if name in by_name
    ]
    plan = plan_landing(base, base_entries, added, mode=derivation)
    if plan.problems:
        raise EntryError("; ".join(plan.problems))
    if not plan.steps:
        return LandingOutcome(plan, committed=False, dry_run=dry_run)
    _verify_plan(root, base_ref, plan)
    if dry_run:
        return LandingOutcome(plan, committed=False, dry_run=True)
    code, out, _err = _git(root, "status", "--porcelain")
    if code != 0 or out.strip():
        raise EntryError(
            "the landing step renames and commits entry files; it "
            "runs on a clean checkout of the branch about to merge, "
            "and this tree has uncommitted changes"
        )
    for step in plan.steps:
        (unreleased / step.old_name).rename(unreleased / step.new_name)
    paths: list[str] = []
    for step in plan.steps:
        paths += [
            f"{UNRELEASED_REL}/{step.old_name}",
            f"{UNRELEASED_REL}/{step.new_name}",
        ]
    code, _out, err = _git(root, "add", "-A", "--", *paths)
    if code != 0:
        raise EntryError(f"git could not stage the landing renames: {err.strip()}")
    message = "changelog: " + "; ".join(
        f"{step.kind} {step.label} ({step.old_name} -> {step.new_name})"
        for step in plan.steps
    )
    code, _out, err = _git(root, "commit", "-m", message)
    if code != 0:
        raise EntryError(f"git could not commit the landing renames: {err.strip()}")
    return LandingOutcome(plan, committed=True, dry_run=False)


def _verify_plan(root: Path, base_ref: str, plan: LandingPlan) -> None:
    """Re-judge the change set as it will stand after the plan's
    renames, with the change check itself: the post-assignment
    tree's changeset, gathered from the same diff and base the
    check judges, must carry no naming refusal. Any other verdict
    the check reaches over the real change set is the check's to
    give in CI — this step certifies only the names it assigns.
    """
    diff = _git_text(root, "diff", "--name-status", f"{base_ref}...HEAD")
    if diff is None:
        raise EntryError(
            f"git could not read the range {base_ref}...HEAD in {root}."
        )
    cs = gather_changeset(root, diff, base_ref)
    renames = {step.old_name: step for step in plan.steps}

    def landed(entry: Entry) -> Entry:
        step = renames.get(entry.name)
        if step is None:
            return entry
        return replace(entry, name=step.new_name, label=step.label)

    cs.pending = [landed(entry) for entry in cs.pending]
    cs.touched = [landed(entry) for entry in cs.touched]
    cs.added_names = {
        renames[name].new_name if name in renames else name
        for name in cs.added_names
    }
    verdict = check_changeset(cs)
    naming = [
        problem
        for problem in verdict.problems
        if "must be named" in problem or "collides" in problem
    ]
    if naming:
        raise EntryError(
            "the landing plan does not pass the change check's own "
            "naming verdict: " + "; ".join(naming)
        )
