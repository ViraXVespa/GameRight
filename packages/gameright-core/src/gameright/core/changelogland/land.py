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
from ..changelogpool import (
    Entry,
    EntryError,
    Version,
    load_entries,
    read_epoch,
    read_mode,
)
from ..found import _git
from .plan import LandingPlan, _added_entry_names, plan_landing


@dataclass
class LandingOutcome:
    plan: LandingPlan
    committed: bool
    dry_run: bool


def land(
    root: Path, base_ref: str, *, dry_run: bool = False,
    today: date | None = None,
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
    branch checkout the step contracts for. Under the weekly
    derivation the step refuses outright, naming the merge act:
    the weekly assignment stands at the merge (``land_merged``),
    never on a branch. ``today`` is the
    weekly mode's landing date (default: the date the step runs)
    — the one clock the step reads, passed in so a caller can
    name the day it lands on.
    """
    unreleased = root / UNRELEASED_REL
    derivation, mode_problem = read_mode(unreleased.parent)
    if mode_problem:
        raise EntryError(mode_problem)
    epoch: date | None = None
    if derivation == "weekly":
        # The weekly assignment reads the repo's declared epoch;
        # a declaration it cannot read refuses the landing
        # plainly, as an unreadable mode does.
        epoch, epoch_problem = read_epoch(unreleased.parent)
        if epoch_problem:
            raise EntryError(epoch_problem)
        # The weekly assignment stands at the merge, not on the
        # branch (the settled form, GR #2027): the count is the
        # merged chain's to give, assigned by this step on the
        # merged tree (land_merged, --merged). A branch-side
        # assignment reads a base that can move between the
        # assignment and the merge — the coupling the form
        # retires, whose doubled counts the old check policed
        # (issue #2067) and the renumber cured (issue #2069).
        raise EntryError(
            "the weekly assignment stands at the merge, not on "
            "the branch: the entry rides unnumbered and its "
            "count is assigned from the merged chain by the "
            "landing step on the merged tree (doc changelog "
            "land --merged); a branch-side assignment reads a "
            "base that can move before the merge and take the "
            "count first"
        )
    if derivation == "pooled":
        raise EntryError(
            "landing assigns sequential chain numbers; this repo "
            "derives pooled — its entries ride versionless and "
            "take the one derived version at the pool assignment "
            "(issue #2128), an assignment-only change set judged "
            "against the planner's recomputation, so there is "
            "nothing for the branch step to assign"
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
    plan = plan_landing(
        base, base_entries, added, mode=derivation,
        epoch=epoch, today=today or date.today(),
    )
    if plan.problems:
        raise EntryError("; ".join(plan.problems))
    if not plan.steps:
        return LandingOutcome(plan, committed=False, dry_run=dry_run)
    _verify_plan(root, base_ref, plan)
    if dry_run:
        return LandingOutcome(plan, committed=False, dry_run=True)
    _commit_steps(
        root, unreleased, plan,
        "the landing step renames and commits entry files; it "
        "runs on a clean checkout of the branch about to merge, "
        "and this tree has uncommitted changes",
    )
    return LandingOutcome(plan, committed=True, dry_run=False)


def _commit_steps(
    root: Path, unreleased: Path, plan: LandingPlan, dirty_refusal: str
) -> None:
    """Perform a landing plan's renames as one mechanical
    commit: the tree must be clean (the refusal is the
    caller's to word — the branch step's checkout and the
    merged tree state the same contract in their own terms),
    each rename touches the filename only, and the commit
    message names every step it carries."""
    code, out, _err = _git(root, "status", "--porcelain")
    if code != 0 or out.strip():
        raise EntryError(dirty_refusal)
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


def labelled_slug_renames(
    removed: list[Entry], added: list[Entry],
) -> dict[str, Entry] | None:
    """Same-label slug renames (issue #1294), or None.

    A labelled entry whose slug changes and whose label does
    not is a correction, not a deletion: the removed name and
    the added name are the one entry. Every removal must pair
    with one added entry of the same label and a different
    slug. An unlabelled removal, or a label that is dropped
    or changed, is not this shape — None, and the deletion
    stands.
    """
    if not removed:
        return None
    pool = [entry for entry in added if not entry.unlabelled]
    used: set[int] = set()
    pairs: dict[str, Entry] = {}
    for old in removed:
        if old.unlabelled:
            return None
        match = None
        for index, new in enumerate(pool):
            if index in used:
                continue
            if new.label == old.label and new.slug != old.slug:
                match = (index, new)
                break
        if match is None:
            return None
        used.add(match[0])
        pairs[match[1].name] = old
    return pairs
