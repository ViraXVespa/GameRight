from __future__ import annotations
from .changeset import ChangeSet, Verdict
from .headings import UNRELEASED_REL
from .versions import derive_version
from .weeklyderived import order_by_landing


def _pool_assignment_verdict(cs: ChangeSet) -> Verdict | None:
    """Judge a pure pool-assignment change set (issue #857).

    The third change-set shape, beside a change and a release: a repo
    whose entries merged under their versionless working names —
    their landing steps skipped — has no route to number the standing
    pool afterwards. The landing step plans only a branch's own added
    entries, and a rename of the standing pool reads to this check as
    deletions, refused before any name is judged. The assignment is
    therefore its own change set, confined to an assignment-only PR:
    every change a rename of a standing working entry to the numbered
    name the machinery's own planner computes over the merge-base's
    standing chain, contents byte-exact, no other file touched,
    CHANGELOG.md unchanged.

    The verdict is a recomputation, never a reading of the diff's own
    claims: the planner (``plan_landing``, the landing step's own
    derivation) runs over the base chain as gathered, and the diff
    must be that assignment whole — the same renames, each carrying
    its entry's bytes unchanged. A wrong number, an altered byte, a
    missing or extra rename is named against the recomputation. A
    change set outside the shape's outline at all — a labelled entry
    among the deleted, a modification among the entry pairs, any path
    outside the entry files, no base ref to recompute against, no
    epoch gathered under the weekly derivation —
    returns None, and the standing refusals speak for it: the learned
    shape certifies one exact diff, and everything else is judged as
    it always was. A stale-base assignment fails the same comparison
    (its numbers are no longer the planner's over the moved base) and
    is cured by re-running the planner on the moved base, inside an
    assignment-only PR.

    The recomputation threads the change set's own gathered state
    (issue #2120): the repo's declared epoch (``cs.epoch``) and the
    run date (``cs.today``), the weekly label's clock, in the same
    form the merge act itself passes them — a weekly planner
    without its epoch raises, and the assignment it produced is
    the merge act's own output, so the verdict that cannot read
    the epoch can never certify it.

    Under the pooled derivation (issue #2128) the shape is the
    pool's own landing step, not a repair of skipped ones: pooled
    entries ride versionless by design, and this assignment is
    the act that numbers them — every standing versionless entry
    renamed to the one version the planner derives over the base
    pool, contents byte-exact, in an assignment-only change set.
    The planner's pooled plan is the recomputation; a rename to
    any other version — a hand copy of the derivation, a chain
    step — fails the comparison like any wrong number.
    """
    if cs.base_ref is None or cs.migrated:
        return None
    if cs.derivation == "weekly" and cs.epoch is None:
        # No epoch to recompute against: the verdict stands
        # down, as the re-form's does — the gather's own epoch
        # problem names the broken declaration, and the
        # standing refusals speak for the set.
        return None
    if cs.other_paths or not cs.removed:
        return None
    if any(not entry.unlabelled for entry in cs.removed):
        return None
    if any(status not in ("D", "A") for status, _path in cs.entry_pairs):
        return None
    deleted_names = {
        path.rsplit("/", 1)[-1]
        for status, path in cs.entry_pairs
        if status == "D"
    }
    added_names = {
        path.rsplit("/", 1)[-1]
        for status, path in cs.entry_pairs
        if status == "A"
    }
    if deleted_names != {entry.name for entry in cs.removed}:
        return None
    # The shape is judged on the diff's raw entry pairs alone, never on
    # the parsed pool's accounting (cs.added_names / cs.touched): a
    # standing entry written before a header existed drops out of the
    # parsed pool under the header rules of the day (issue #861), and
    # the assignment route exists exactly for pools that predate the
    # current rules. The pair set, the recomputation, and the raw
    # texts are the whole evidence.
    if len(cs.entry_pairs) != len(deleted_names) + len(added_names):
        return None

    from ..changelogland import plan_landing

    # The verdict's problems are its own — the recomputation's, the
    # comparison's, the byte check's. The gather's parse problems are
    # NOT inherited: they judge the standing pool's health under the
    # header rules of the day (a pool written before the kind: header
    # carries one per entry, issue #861), which is the landed-tree
    # check's verdict to give, not a reason to refuse the assignment
    # that numbers the pool.
    problems: list[str] = []
    pool = [entry for entry in cs.base_pending if entry.unlabelled]
    if cs.derivation == "weekly":
        # The one ordering (issue #2129): the pool takes its
        # counts in landing order, from the gather's landing
        # indices over the base ref — the order the merge act
        # computes over the merged tree's own walk.
        pool = order_by_landing(pool, cs.base_landing)
    else:
        pool = sorted(pool, key=lambda entry: entry.name)
    plan = plan_landing(
        cs.base, cs.base_pending, pool, mode=cs.derivation,
        epoch=cs.epoch, today=cs.today,
    )
    problems.extend(plan.problems)
    expected: set[tuple[str, str]] = set()
    for step in plan.steps:
        expected.add(("D", f"{UNRELEASED_REL}/{step.old_name}"))
        expected.add(("A", f"{UNRELEASED_REL}/{step.new_name}"))
    actual = set(cs.entry_pairs)
    for status, path in sorted(expected - actual):
        name = path.rsplit("/", 1)[-1]
        if status == "D":
            problems.append(
                f"{name}: the pool assignment the planner computes over "
                f"the base chain renames this standing entry, but this "
                "change does not carry the rename — a pool assignment "
                "numbers the whole standing pool or none of it"
            )
        else:
            step = next(s for s in plan.steps if s.new_name == name)
            problems.append(
                f"{step.old_name}: the pool assignment names it "
                f"{step.new_name}, but this change does not carry the "
                "rename under that name — a pool assignment numbers "
                "the whole standing pool or none of it"
            )
    for status, path in sorted(actual - expected):
        name = path.rsplit("/", 1)[-1]
        if status == "A":
            problems.append(
                f"{name}: this change renames an entry to a name the "
                "planner's assignment over the base chain does not "
                "compute — the assignment is the recomputation over "
                f"{cs.base_ref}, never the diff's own claim; re-run "
                "the planner on the moved base if the base has moved"
            )
        else:
            problems.append(
                f"{name}: this change deletes a standing entry the "
                "pool assignment does not rename — a pool assignment "
                "renames the standing pool, it deletes nothing else"
            )
    if not problems:
        for step in plan.steps:
            before = cs.base_entry_texts.get(step.old_name)
            after = cs.pending_entry_texts.get(step.new_name)
            if before is None or after is None:
                problems.append(
                    f"{step.old_name}: the rename to {step.new_name} "
                    "cannot be certified byte-exact — one side's text "
                    "could not be read; an assignment is certified on "
                    "the entries' bytes, never on their names alone"
                )
            elif before != after:
                problems.append(
                    f"{step.old_name}: its contents changed under the "
                    f"rename to {step.new_name} — an assignment "
                    "renames an entry, it never edits one; the prose "
                    "and bump stand byte-identical"
                )
    version = derive_version(cs.base, cs.pending, cs.derivation)
    ships = any(entry.ship for entry in cs.pending) if cs.pending else None
    return Verdict(
        ok=not problems,
        mode="assignment",
        problems=problems,
        version=version,
        ships=ships,
        assigned=len(plan.steps) if not problems else 0,
    )
