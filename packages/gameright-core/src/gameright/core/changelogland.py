"""The changelog landing step: assignment at landing (issue #655).

The sequential label is an auto-increment the machinery gives at
landing (the Author's ruling, 2026-12-14), not a claim an authoring
desk makes. An entry in flight carries its bump and prose under
``next-<slug>.md``; this step, on the branch's clean checkout
against the live base ref, assigns the chain's next number from
the chain standing then. A claimed label the chain has taken is
renamed here, prose and bump byte-identical, before the merge.
The module writes only entry filenames, as one commit, and re-runs
the change check's naming verdict before it writes. A pooled repo
has nothing to assign, and landing there is refused. The
version-labelled shape (issue #761) is the same act over a
provisional label. The weekly shape (issue #1994) is the same
act over the calendar: the label is the landing date's week
under the repo's declared epoch, and the count one past the
week's standing counts in the live chain — so a landing ahead
of this one in the same week stands read, and the count it
took is never taken twice. A same-label slug rename is not this step's
act: the change check certifies it (``labelled_slug_renames``,
issue #1294) — the removed and added names are the one entry,
and a label that is dropped or changed is still a deletion.

Names already claimed are corrected here, not by a person after a
red merged head: the rename touches the filename only, because an
unreleased entry's name carries no content of its own. Placement
stays the changelog family's: derivation lives in changelogpool and
changelog, and this module is the consumer that writes at merge.
The step refuses a plan the naming verdict would refuse, and it
refuses a checkout that is not the clean branch it contracts for.
A naming refusal stops the commit: the post-assignment tree is
re-judged first, and the step writes nothing the check refuses.
The check's own words name that refusal.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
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
from .changelogpool import (
    Entry,
    EntryError,
    Version,
    load_entries,
    read_epoch,
    read_mode,
)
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
    *,
    epoch: date | None = None,
    today: date | None = None,
) -> LandingPlan:
    """Plan one landing against a chain read from a base ref.

    ``added`` is the change set's own new entries (in landing
    order — the caller passes them in filename order); each is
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
    is a problem the plan names: the scheme carries none.
    """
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
    branch checkout the step contracts for. ``today`` is the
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
