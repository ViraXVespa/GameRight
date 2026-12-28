"""The landing step on the merged tree: the merge act.

Split from ``land`` so each module stands under the file cap;
the branch step and the merge act share the plan, the outcome
shape and the commit machinery (``_commit_steps``), and differ
in what they read: the branch step reads a live base ref the
merge has not yet taken, the merge act reads the merged tree
itself.
"""
from __future__ import annotations
from dataclasses import replace
from datetime import date
from pathlib import Path
from ..changelog import (
    CHANGELOG_REL,
    UNRELEASED_REL,
    _weekly_landing_indices,
    base_from,
    git_tags,
    order_by_landing,
    standing_label_problems,
    standing_weekly_problems,
)
from ..changelogpool import (
    Entry,
    EntryError,
    Version,
    load_entries,
    read_epoch,
    read_mode,
)
from .land import LandingOutcome, _commit_steps
from .plan import LandingPlan, plan_landing


def land_merged(
    root: Path, *, dry_run: bool = False,
    today: date | None = None,
) -> LandingOutcome:
    """Run the landing step on the merged tree at ``root``.

    The merge act (the settled form, GR #2027): the checkout
    stands on the merged tree — main at or after the merge —
    and every versionless working entry standing in its pool
    takes its number from the merged chain itself. The tree's
    standing labelled entries are the chain, the tree's own
    changelog and tags its base, and the assignments are
    computed in the one ordering (issue #2129): under the
    weekly derivation, in landing order — the order the
    standing entries landed, read from this tree's own
    history — the order the change check's recomputation
    computes over the same record, so the act and the check
    assign one pool one set of counts. There is no
    base ref and no branch: the read set is the chain the
    assignment extends, so no landing can slip between the
    assignment and the merge — the merge has already happened,
    and the act performs the assignment and only the
    assignment. The plan is verified against the mode's
    standing judge (see ``_verify_merged_plan``), then —
    unless ``dry_run`` — the renames are performed and
    committed as one mechanical commit; the tree must be
    clean, as the branch step's tree must. A pooled repo
    refuses, as the branch step refuses there: its assignment
    is the pool assignment's own act (issue #2128), not the
    merge act's. ``today`` is the weekly mode's landing date
    (default: the date the step runs) — the one clock the
    step reads, passed in so a caller can name the day the
    merge lands on.
    """
    unreleased = root / UNRELEASED_REL
    derivation, mode_problem = read_mode(unreleased.parent)
    if mode_problem:
        raise EntryError(mode_problem)
    if derivation == "pooled":
        raise EntryError(
            "landing assigns chain numbers; this repo derives "
            "pooled — its entries ride versionless and take "
            "the one derived version at the pool assignment "
            "(issue #2128), an assignment-only change set "
            "judged against the planner's recomputation, so "
            "there is nothing for the merge act to assign"
        )
    epoch: date | None = None
    if derivation == "weekly":
        epoch, epoch_problem = read_epoch(unreleased.parent)
        if epoch_problem:
            raise EntryError(epoch_problem)
    entries, problems = load_entries(unreleased, derivation)
    if problems:
        raise EntryError("; ".join(problems))
    subjects = [entry for entry in entries if entry.unlabelled]
    if derivation == "weekly":
        # The one ordering (issue #2129): the walk over this
        # tree's HEAD dates each standing entry's landing, and
        # the subjects take their counts in landing order —
        # the order the check's recomputation computes over
        # the same record.
        subjects = order_by_landing(
            subjects, _weekly_landing_indices(root, "HEAD", entries)
        )
    else:
        subjects = sorted(subjects, key=lambda entry: entry.name)
    if not subjects:
        return LandingOutcome(
            LandingPlan([], 0, []), committed=False, dry_run=dry_run
        )
    chain = [entry for entry in entries if not entry.unlabelled]
    changelog_path = root / CHANGELOG_REL
    base_text = (
        changelog_path.read_text(encoding="utf-8")
        if changelog_path.is_file()
        else ""
    )
    base, _source = base_from(git_tags(root), base_text)
    landing_day = today or date.today()
    plan = plan_landing(
        base, chain, subjects, mode=derivation,
        epoch=epoch, today=landing_day,
    )
    if plan.problems:
        raise EntryError("; ".join(plan.problems))
    if not plan.steps:
        return LandingOutcome(plan, committed=False, dry_run=dry_run)
    _verify_merged_plan(
        root, entries, subjects, plan, derivation,
        base=base, chain=chain, epoch=epoch, today=landing_day,
    )
    if dry_run:
        return LandingOutcome(plan, committed=False, dry_run=True)
    _commit_steps(
        root, unreleased, plan,
        "the merge act renames and commits entry files; it "
        "runs on a clean checkout of the merged tree, and this "
        "tree has uncommitted changes",
    )
    return LandingOutcome(plan, committed=True, dry_run=False)


def _verify_merged_plan(
    root: Path,
    entries: list[Entry],
    subjects: list[Entry],
    plan: LandingPlan,
    derivation: str,
    *,
    base: Version,
    chain: list[Entry],
    epoch: date | None,
    today: date,
) -> None:
    """Judge the post-assignment pool with the mode's standing
    judge: the merge act refuses when its assignment introduces
    a problem the standing pool did not already carry. The
    standing corpus's own findings are the landed-tree check's
    to name, not this act's to inherit — the act certifies
    only the names it assigns, as the branch step's verify
    certifies only its own.

    Under the weekly derivation the plan is judged first
    against the recomputation (issue #2129): the expected
    plan is re-planned from a fresh walk of this tree's
    history, its subjects in the one ordering, and a step
    the recomputation does not compute is refused with the
    expected assignment named — the act catches a divergence
    from the check's ordering before its commit, not the
    check at the PR after it."""
    if derivation == "weekly":
        expected = plan_landing(
            base, chain,
            order_by_landing(
                subjects,
                _weekly_landing_indices(root, "HEAD", entries),
            ),
            mode="weekly", epoch=epoch, today=today,
        )
        planned = {
            step.old_name: step.new_name for step in plan.steps
        }
        recomputed = {
            step.old_name: step.new_name for step in expected.steps
        }
        divergent = [
            f"{old}: the recomputation over this tree's "
            f"history assigns {recomputed.get(old)}, not "
            f"{planned.get(old)} — one ordering, computed by "
            "the act and the check alike (issue #2129)"
            for old in sorted(set(planned) | set(recomputed))
            if planned.get(old) != recomputed.get(old)
        ]
        if divergent:
            raise EntryError(
                "the merged assignment diverges from the "
                "recomputation: " + "; ".join(divergent)
            )
    judge = (
        standing_weekly_problems
        if derivation == "weekly"
        else standing_label_problems
    )
    before = set(judge(entries))
    renames = {step.old_name: step for step in plan.steps}

    def landed(entry: Entry) -> Entry:
        step = renames.get(entry.name)
        if step is None:
            return entry
        return replace(entry, name=step.new_name, label=step.label)

    after = set(judge([landed(entry) for entry in entries]))
    introduced = sorted(after - before)
    if introduced:
        raise EntryError(
            "the merged assignment does not pass the standing "
            "judge's verdict: " + "; ".join(introduced)
        )


