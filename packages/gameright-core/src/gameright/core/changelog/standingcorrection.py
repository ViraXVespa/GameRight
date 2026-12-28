from __future__ import annotations
from ..changelogpool import Entry
from .changeset import ChangeSet
from .headings import UNRELEASED_REL


def _standing_correction_renames(
    cs: ChangeSet,
) -> dict[str, Entry] | None:
    """The standing-label correction rename (GR #2328, census
    shape U3), or None.

    The labelled standing judge prescribes its own cure for a
    hand-carried standing label: "Rename it to its step: the
    rename is the correction's whole content, its prose and
    bump byte-identical" (``standing_label_problems``). Until
    this claim, no route would carry that change set: the pool
    assignment stands down on a labelled removal, the
    same-label slug renames require the label the correction
    changes, and a CHANGELOG.md change beside it routes to the
    release branch, which refuses the rename's target as an
    added entry — the prescribed cure could not land while the
    entry it corrects stands in the pool. The sequential
    derivation meets the identical refusal on the same path:
    its standing labels are judged by the same chain walk (the
    merge act's verify judges them with it), so the correction
    stands for both derivations in one form.

    The shape is the prescription's own outline: exactly one
    rename pair and nothing else — a standing labelled entry
    deleted under its standing name, the same slug added under
    a different label, contents byte-identical, no other file
    touched. The claim is a recomputation, never a reading of
    the diff's claim: the standing judge runs over the base
    pool as gathered, and the added name must be the name the
    judge's problem for this entry prescribes — the step the
    chain makes it. A rename the judge does not prescribe (a
    lawful entry renamed anyway, a step the chain does not
    make, an edit riding under the rename, a second entry
    beside it) is not this shape: the claim stands down, and
    the standing refusals speak for the set exactly as they
    did. The claim returns the renames in the slug renames'
    form, so entry mode judges the set as it judges theirs:
    the renamed entry keeps its standing place, and the
    correction counts as the change's one entry.
    """
    if cs.derivation not in ("labelled", "sequential"):
        return None
    if cs.base_ref is None or cs.migrated:
        return None
    if cs.other_paths or len(cs.removed) != 1 or len(cs.touched) != 1:
        return None
    old = cs.removed[0]
    if old.unlabelled:
        return None
    new = cs.touched[0]
    if new.name not in cs.added_names:
        return None
    if new.unlabelled or new.slug != old.slug or new.label == old.label:
        return None
    if set(cs.entry_pairs) != {
        ("D", f"{UNRELEASED_REL}/{old.name}"),
        ("A", f"{UNRELEASED_REL}/{new.name}"),
    }:
        return None

    from .check import standing_label_problems

    # The prescription, in the standing judge's own words: its
    # problem for this entry names the step the chain makes it.
    prescribed: str | None = None
    for problem in standing_label_problems(cs.base_pending):
        if not problem.startswith(f"{old.name}:"):
            continue
        marker = "so the entry is named "
        if marker not in problem or "Rename it to its step" not in problem:
            continue
        prescribed = (
            problem.split(marker, 1)[1].split(". Rename it", 1)[0].strip()
        )
        break
    if prescribed is None or prescribed != new.name:
        return None
    before = cs.base_entry_texts.get(old.name)
    after = cs.pending_entry_texts.get(new.name)
    if before is None or after is None or before != after:
        # The prescription's whole content is the rename, its
        # prose and bump byte-identical; a set that edits under
        # the rename is not the correction it prescribes.
        return None
    return {new.name: old}
