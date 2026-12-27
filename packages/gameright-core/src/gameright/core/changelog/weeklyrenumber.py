from __future__ import annotations
from ..changelogpool import (
    ENTRY_RE,
    WORKING_RE,
    Entry,
    Version,
)
from .changeset import ChangeSet, Verdict
from .versions import derive_version


def _name_parts(name: str) -> tuple[Version | None, str] | None:
    """A filename's (label, slug): the labelled form's version
    and slug, the working form's None and slug, or None when the
    name is neither form."""
    match = ENTRY_RE.match(name)
    if match:
        return Version(*(int(part) for part in match.groups()[:3])), match.group(4)
    working = WORKING_RE.match(name)
    if working:
        return None, working.group(1)
    return None


def _derived_label(cs: ChangeSet, name: str) -> Version | None:
    """The label the weekly derivation assigns a base entry, read
    from its derived name in ``cs.base_derived`` — None when no
    derived name stands for it, or the derived name is a working
    name. (Datability is read from ``cs.base_landing``, never
    from this map: an undated entry's derived name is its
    standing name, which a dated entry standing at its derived
    position also reads as.)"""
    derived = cs.base_derived.get(name)
    if derived is None:
        return None
    parts = _name_parts(derived)
    return parts[0] if parts else None


def _weekly_targeted_renumber_verdict(cs: ChangeSet) -> Verdict | None:
    """Judge a targeted renumber: a doubled count's later landing
    renamed to the week's next free count, under a Corrections
    entry (issue #2069).

    The shape's standing since GR #2027: a **historical cure**.
    A doubled count could form only while the weekly assignment
    stood on the branch, against a base that could move before
    the merge; the assignment now stands at the merge
    (``doc changelog land --merged``), where the merged chain
    is the read set and a count cannot be taken twice, so no
    new doubling can form. Doublings already standing in a
    landed pool — the branch-assignment era's record — remain
    this verdict's to cure, judged on the claim below; nothing
    in the standing flow routes a change here.

    The weekly re-form judges a rename of standing entries by
    recomputation — the whole pool renamed to its landing
    history's names, or none of it. A correction of the parallel
    landing race (issue #2067) is a narrower act with its own
    claim: a count two branches derived off one chain head stands
    taken twice in the landed pool, and the cure renames the
    later landing of each doubled count to the count the landing
    arithmetic derives next — one past the week's standing
    counts, in the renames' landing order — leaving every other
    standing number untouched, because a standing count is a
    historical record other records cite. The change set claims
    the shape by its outline: renames of labelled standing
    entries, each to the same slug under a new count, plus
    exactly one added entry that is no rename's target — the
    Corrections entry, the correcting change's own entry, which
    names the collisions it cures. A change set outside that
    outline returns None, and the standing verdicts (the re-form
    first among them) judge it as they always have; the re-form
    carries no Corrections entry, so the two shapes never claim
    the same diff.

    A claimed shape is judged on its own terms, each named as a
    problem when it fails: every renamed entry stood as the
    later landing of a count taken twice in the base pool (its
    landing's order read from the same history walk the re-form
    recomputes over, gathered as ``cs.base_landing`` and
    ``cs.base_derived`` — an entry the history cannot date
    stands in neither, so no later landing can be certified
    for it); every target is the count the
    landing arithmetic derives for it, a count the base pool
    does not hold; every rename is byte-identical, certified on
    the entries' texts; and the Corrections entry names each
    renamed entry it cures. The verdict's problems are its own —
    the gather's parse problems judge the standing pool's
    health, not this act, as with the sibling shapes.
    """
    if cs.derivation != "weekly" or cs.base_ref is None:
        return None
    if cs.epoch is None or not cs.base_derived:
        return None
    if cs.changelog_changed or not cs.removed:
        return None
    if any(status not in ("D", "A") for status, _p in cs.entry_pairs):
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
    if any(entry.unlabelled for entry in cs.removed):
        return None
    # Pair each rename by slug: a deleted entry and the added
    # name that carries its slug forward under a new label.
    added_by_slug: dict[str, list[str]] = {}
    for name in added_names:
        parts = _name_parts(name)
        if parts is None:
            return None
        added_by_slug.setdefault(parts[1], []).append(name)
    pairs: list[tuple[Entry, str]] = []
    targets: set[str] = set()
    for entry in cs.removed:
        candidates = [
            name
            for name in added_by_slug.get(entry.slug, [])
            if name != entry.name and name not in targets
        ]
        if len(candidates) > 1:
            # Two renames carrying one slug forward (a slug
            # standing under two counts, both corrected): the
            # entries' bytes pair them, as the rename's own
            # byte-exactness term will judge them.
            before = cs.base_entry_texts.get(entry.name)
            candidates = [
                name
                for name in candidates
                if before is not None
                and cs.pending_entry_texts.get(name) == before
            ]
        if len(candidates) != 1:
            return None
        pairs.append((entry, candidates[0]))
        targets.add(candidates[0])
    corrections = sorted(added_names - targets)
    if len(corrections) != 1:
        return None
    corrections_name = corrections[0]
    if corrections_name not in cs.added_names:
        return None

    problems: list[str] = []
    base_by_label: dict[Version, list[Entry]] = {}
    for entry in cs.base_pending:
        if entry.label is not None:
            base_by_label.setdefault(entry.label, []).append(entry)
    week_counts: dict[int, list[int]] = {}
    for entry in cs.base_pending:
        label = entry.label
        if label is not None and label.major == 0 and label.minor >= 1:
            week_counts.setdefault(label.minor, []).append(label.patch)

    # The targets the landing arithmetic derives: per week, one
    # past the week's highest standing count, taken in the
    # renames' landing order — the base ref's first-parent order,
    # the derived count ranking landings within one commit, as
    # the derivation itself counts them.
    def landing_key(entry: Entry) -> tuple[int, int, str]:
        derived = _derived_label(cs, entry.name)
        return (
            cs.base_landing.get(entry.name, -1),
            derived.patch if derived is not None else -1,
            entry.name,
        )

    def landing_order(pair: tuple[Entry, str]) -> tuple[int, int, int, str]:
        index, patch, name = landing_key(pair[0])
        return (pair[0].label.minor, index, patch, name)

    expected_targets: dict[str, Version] = {}
    next_count: dict[int, int] = {}
    for entry, _target in sorted(pairs, key=landing_order):
        week = entry.label.minor
        if week not in next_count:
            next_count[week] = max(week_counts.get(week, []), default=0) + 1
        expected_targets[entry.name] = Version(0, week, next_count[week])
        next_count[week] += 1

    for entry, target_name in pairs:
        label = entry.label
        holders = base_by_label.get(label, [])
        if len(holders) < 2:
            problems.append(
                f"{entry.name}: the count {label} this change "
                "renames away from stands under this entry alone "
                "in the base pool — a targeted renumber corrects "
                "a count taken twice, the parallel landing race's "
                "doubling; an entry whose count no other entry "
                "holds is not the shape's to rename"
            )
        else:
            derived = _derived_label(cs, entry.name)
            if entry.name not in cs.base_landing or derived is None:
                problems.append(
                    f"{entry.name}: the base ref's history cannot "
                    "date this entry's landing, so it cannot be "
                    "certified the later landing of the doubled "
                    f"count {label} — a targeted renumber renames "
                    "the later landing, the earlier keeps its "
                    "count, and an undated landing is neither"
                )
            else:
                own_key = (cs.base_landing[entry.name], derived.patch)
                undated = [
                    other.name
                    for other in holders
                    if other.name != entry.name
                    and other.name not in cs.base_landing
                ]
                later = []
                for other in holders:
                    if other.name == entry.name or other.name in undated:
                        continue
                    other_derived = _derived_label(cs, other.name)
                    other_key = (
                        cs.base_landing[other.name],
                        other_derived.patch
                        if other_derived is not None
                        else label.patch,
                    )
                    if other_key >= own_key:
                        later.append(other.name)
                if undated:
                    problems.append(
                        f"{entry.name}: the base ref's history "
                        f"cannot date the landing of "
                        f"{', '.join(sorted(undated))}, the other "
                        f"holder of the doubled count {label}, so "
                        "which landing is the later one cannot be "
                        "certified — a targeted renumber renames "
                        "the later landing, and an order the "
                        "history cannot state is not its to claim"
                    )
                if later:
                    problems.append(
                        f"{entry.name}: this entry is not the "
                        f"later landing of the doubled count "
                        f"{label} — {', '.join(sorted(later))} "
                        "landed no earlier under the base ref's "
                        "history, and the earlier landing of a "
                        "doubled count keeps its count; the later "
                        "landing is the rename's subject"
                    )
        target_parts = _name_parts(target_name)
        target_label = target_parts[0] if target_parts else None
        expected = expected_targets[entry.name]
        if target_label != expected:
            problems.append(
                f"{entry.name}: this change renames it to "
                f"{target_name}, but the landing arithmetic over "
                f"the base pool derives {expected}-{entry.slug}.md "
                "— one past the week's standing counts, in the "
                "renames' landing order, a count the base pool "
                "does not hold; a targeted renumber takes the "
                "derived count, never a hand-carried one"
            )
        before = cs.base_entry_texts.get(entry.name)
        after = cs.pending_entry_texts.get(target_name)
        if before is None or after is None:
            problems.append(
                f"{entry.name}: the rename to {target_name} "
                "cannot be certified byte-exact — one side's "
                "text could not be read; a renumber is certified "
                "on the entries' bytes, never on their names alone"
            )
        elif before != after:
            problems.append(
                f"{entry.name}: its contents changed under the "
                f"rename to {target_name} — a renumber renames "
                "an entry, it never edits one; the prose and "
                "bump stand byte-identical"
            )
    corrections_text = cs.pending_entry_texts.get(corrections_name)
    if corrections_text is None:
        problems.append(
            f"{corrections_name}: the Corrections entry's text "
            "could not be read, so the collisions it names cannot "
            "be judged — a targeted renumber is carried by its "
            "correction record, never by the renames alone"
        )
    else:
        for entry, _target in pairs:
            if entry.name not in corrections_text:
                problems.append(
                    f"{corrections_name}: the Corrections entry "
                    f"does not name {entry.name} — a targeted "
                    "renumber's correction record names each "
                    "collision it cures, by the entry's filename"
                )
    version = derive_version(cs.base, cs.pending, cs.derivation)
    ships = any(entry.ship for entry in cs.pending) if cs.pending else None
    return Verdict(
        ok=not problems,
        mode="assignment",
        problems=problems,
        version=version,
        ships=ships,
        assigned=len(pairs) if not problems else 0,
        assigned_note=(
            "a targeted renumber, judged on its own claim — the "
            "later landing of each doubled count renamed to the "
            "week's next free count, under the Corrections entry "
            "(issue #2069)"
        ),
    )
