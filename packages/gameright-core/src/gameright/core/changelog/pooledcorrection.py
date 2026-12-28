from __future__ import annotations
from ..changelogpool import next_version
from .changeset import ChangeSet, Verdict
from .headings import UNRELEASED_REL
from .versions import derive_version


def _pooled_correction_verdict(cs: ChangeSet) -> Verdict | None:
    """Judge a pooled pool correction (GR #2328, census shape U2).

    A pooled entry standing under a label the pool's derivation
    does not compute — a hand-set label that entry mode's pooled
    block passed over as it landed, or a copy the derivation has
    since moved past — stood invisible to the whole family: no
    verdict named it, and no act could rename it, because the
    pool assignment's subjects are the versionless entries and
    a labelled standing entry is never among them. The planner
    itself already carries the form the cure needs: under the
    pooled derivation a carried name is a copy of a derivation,
    and the recomputation replaces the copy — a subject naming
    any version but the derived one is assigned over its stale
    copy (``_plan_pooled``). What was missing is a claim that
    feeds the planner those subjects. This verdict is that
    claim, and the choice of form stands here: the derivation
    claims the label, rather than a landed-tree standing judge
    naming it — the family's standing judges are pool-alone
    forms (the labelled chain walk, the weekly scheme), and a
    pooled label's lawfulness is not readable from the pool
    alone, because every past assignment's output is a label
    the current derivation no longer computes; the base and
    the recomputation are the derivation's own ground, and
    they are this verdict's.

    The shape, beside the pool assignment's: an assignment-only
    change set whose renames are the planner's recomputation
    over the base chain, where the subjects are every standing
    entry the derivation would rename — the versionless entries
    and the labelled entries standing under a name it does not
    compute — each renamed byte-exact to the one derived
    version, the whole subject set or none of it, no other file
    touched, CHANGELOG.md unchanged. A set carrying no labelled
    removal is the plain assignment's ground and never reaches
    here (that verdict claims it first, and stands unchanged);
    a set whose pairs are not renames of one slug — a bare
    deletion, an unrelated addition — is not this shape either,
    and stands down so the standing refusals speak for it, as
    they always have. Within the shape, every divergence from
    the recomputation is named against it: a subject the set
    does not rename, a rename to a name the derivation does
    not compute, a byte changed under a rename.
    """
    if cs.derivation != "pooled":
        return None
    if cs.base_ref is None or cs.migrated:
        return None
    if cs.other_paths or not cs.removed:
        return None
    if not any(not entry.unlabelled for entry in cs.removed):
        # No labelled removal: a pure versionless assignment,
        # the pool assignment verdict's own ground — it claims
        # the set before this one is tried, and its verdict
        # stands exactly as it stood.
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
    if len(cs.entry_pairs) != len(deleted_names) + len(added_names):
        return None
    # Rename-shaped, or not this shape: every removal pairs
    # with an addition of the same slug. A bare deletion and
    # an unrelated addition stand down here — the invalid
    # verdict is their standing judgement, unchanged.
    pending_by_name = {entry.name: entry for entry in cs.pending}
    added_entries = [pending_by_name.get(name) for name in added_names]
    if any(entry is None for entry in added_entries):
        return None
    if sorted(entry.slug for entry in cs.removed) != sorted(
        entry.slug for entry in added_entries
    ):
        return None
    derived = next_version(cs.base, cs.base_pending)
    if derived is None:
        return None
    # The subjects: every standing entry the derivation would
    # rename — the versionless, and the labelled standing
    # under a name the derivation does not compute. A labelled
    # entry already naming the derived version is no subject:
    # it stands as the planner leaves it standing.
    subjects = sorted(
        (
            entry
            for entry in cs.base_pending
            if entry.unlabelled or entry.label != derived
        ),
        key=lambda entry: entry.name,
    )

    from ..changelogland import plan_landing

    problems: list[str] = []
    plan = plan_landing(
        cs.base, cs.base_pending, subjects, mode="pooled",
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
                f"{name}: the pool correction the planner computes "
                "over the base chain renames this standing entry, "
                "but this change does not carry the rename — a "
                "pool correction renames every standing entry the "
                "derivation had not computed, or none of them"
            )
        else:
            step = next(s for s in plan.steps if s.new_name == name)
            problems.append(
                f"{step.old_name}: the pool correction names it "
                f"{step.new_name}, but this change does not carry "
                "the rename under that name — a pool correction "
                "renames every standing entry the derivation had "
                "not computed, or none of them"
            )
    for status, path in sorted(actual - expected):
        name = path.rsplit("/", 1)[-1]
        if status == "A":
            problems.append(
                f"{name}: this change renames an entry to a name "
                "the pool's derivation over the base chain does "
                "not compute — the correction is the recomputation "
                f"over {cs.base_ref}, never the diff's own claim; "
                "re-run the planner on the moved base if the base "
                "has moved"
            )
        else:
            problems.append(
                f"{name}: this change deletes a standing entry the "
                "pool correction does not rename — a pool "
                "correction renames the entries the derivation had "
                "not computed, it deletes nothing else"
            )
    if not problems:
        for step in plan.steps:
            before = cs.base_entry_texts.get(step.old_name)
            after = cs.pending_entry_texts.get(step.new_name)
            if before is None or after is None:
                problems.append(
                    f"{step.old_name}: the rename to {step.new_name} "
                    "cannot be certified byte-exact — one side's "
                    "text could not be read; a correction is "
                    "certified on the entries' bytes, never on "
                    "their names alone"
                )
            elif before != after:
                problems.append(
                    f"{step.old_name}: its contents changed under "
                    f"the rename to {step.new_name} — a correction "
                    "renames an entry, it never edits one; the "
                    "prose and bump stand byte-identical"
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
        assigned_note=(
            "a pool correction, judged against the planner's "
            "recomputation over the base chain — the standing "
            "entries the derivation had not computed renamed to "
            "its one version (GR #2328)"
        ),
    )
