from __future__ import annotations
from ..changelogpool import (
    BUMPS,
    ENTRY_RE,
    KINDS,
    Entry,
    EntryError,
    Version,
    apply_bump,
    declared_reset,
    declared_version,
    is_working_name,
    largest_bump,
    load_entries,
    next_version,
    parse_entry,
    parse_mode_declaration,
    parse_version,
    read_entries_toggle,
    read_mode,
)
from .changeset import ChangeSet, Verdict
from .entry_mode import _entry_mode_problems
from .release_verdict import _release_verdict, _removed_renames
from .versions import derive_version


def check_changeset(cs: ChangeSet) -> Verdict:
    """Validate one change set against the scheme's rules.

    A normal change set carries exactly one new (or corrected) entry and
    deletes none. Corrections that change nothing a standing entry
    declares or says — a format migration's classification pass —
    are not the change's entry and ride beside it (see the count
    in the body). A pool assignment deletes standing working entries
    and adds their numbered names — renames only, judged against the
    landing planner's recomputation over the base chain (see
    ``_pool_assignment_verdict``). A pool correction is that form
    extended to the standing entries the derivation had not
    computed: a pooled entry standing under a hand-set or stale
    label is renamed with the versionless subjects, to the one
    derived version, judged by the same recomputation (see
    ``_pooled_correction_verdict``). A weekly entry carried under a
    number at the change's landing head — the head containing the
    base ref's tip, where a number can stand only as the
    machinery's own output (a composition's assignment over the
    head, or a hand's) — is judged by the same recomputation over
    the base chain (see ``_landing_head_problems``); on any other
    head a carried weekly number keeps the form refusal. A weekly
    entry standing unnumbered at the same head is the expected
    state — the assignment stands at the merge (DD #3131) — and
    is judged against the number the merge act will assign,
    recorded as its position-to-be (see
    ``_landing_head_unnumbered``). The same head's pool
    renames — the merge act numbers the standing pool beside
    the change's own entry, so a standing working entry's
    rename stands in the set as a removal — are claimed by
    the same recomputation on the removal side (see
    ``_landing_head_renames``); a removal it does not compute
    is refused with the expected assignment named. A weekly re-form renames a
    standing pool whole to the names its landing history derives
    under the weekly scheme — renames only, judged against the
    derivation recomputed over the base ref's own history (see
    ``_weekly_reform_verdict``). A targeted renumber renames the
    later landing of each of a set of doubled counts to the
    week's next free count, under a Corrections entry naming the
    collisions — judged on its own claim, beside the re-form
    (see ``_weekly_targeted_renumber_verdict``). A standing-label
    correction is the one rename the standing judge itself
    prescribes — a labelled or sequential entry renamed to the
    step the chain makes it, the rename its whole content (see
    ``_standing_correction_renames``). A release change set deletes pending entries and
    changes CHANGELOG.md; it may leave pending only entries labelled
    for a later version — the labelled next pool (issue #152; a
    restart, which redraws the version line, still consumes the whole
    pool, and a reset naming the release's version on the standing
    line — a named release — leaves ``ship: no`` entries standing
    held (issue #1212) — see ``_release_pending_scope``). Its new top
    version is the version the releaser names — the heading the
    change set's CHANGELOG carries — and the package version file
    must match it; a ``reset:`` declaration among the consumed
    entries is the pool-carried form of the same name and must agree
    with it. The pool's derivation is never consulted for a release:
    it stands as the ``next`` suggestion, advice beside the name
    (issue #1192). A sequential entry carries the next-step
    label; a labelled entry is judged by its position-to-be,
    and standing labels are judged on landed trees.
    """
    problems = list(cs.problems)
    if cs.removed and cs.changelog_changed:
        return _release_verdict(cs, problems)

    renames = _removed_renames(cs, problems)
    if isinstance(renames, Verdict):
        return renames
    mode = "entry"
    positions: dict[str, Version] = {}
    if cs.entries_required:
        _entry_mode_problems(cs, problems, renames, positions)
    version = derive_version(cs.base, cs.pending, cs.derivation)
    ships = any(entry.ship for entry in cs.pending) if cs.pending else None
    return Verdict(
        not problems, mode, problems, version, ships, len(cs.migrated),
        0, positions,
    )


def standing_label_problems(entries: list[Entry]) -> list[str]:
    """Judge a labelled pool's standing labels on a landed tree.

    The local check's half of the labelled mode (issue #761): in
    flight no label is judged, so the standing record is judged
    here, where it stands. The walk reads the labelled entries
    in label order and holds each distinct label against the
    chain the entries standing before it form: a label is lawful
    when some entry carrying it takes the step into it — its own
    bump raising the head the earlier entries stand at, or its
    declared ``reset:`` target, which a restart entry's label
    must equal. The pool's first standing label stands free: its
    provenance is the repo's own history (entries consumed
    before this scheme read them, a pool re-based), which no
    landed tree can re-derive. A label repeated at the head is
    the standing record of two landings authored against one
    head — history, judged as history; the machinery's own
    assignments never repeat one. A label no step reaches is a
    hand-carried number standing where an assignment belongs,
    and is named with the step the chain makes it. A versionless
    working entry standing in the pool was merged without its
    landing step, and is named the same way the release scope
    names one. An entry standing without a ``kind:`` header —
    written before the category existed — is named here too,
    with its migration path (classification), since this judge
    is where standing records are held to the current format.
    Pure: entries in, problem strings out.
    """
    problems: list[str] = []
    for entry in entries:
        if entry.unlabelled:
            problems.append(
                f"{entry.name}: a versionless working entry standing "
                "in the pool — its number is assigned by its landing "
                "step (doc changelog land) before it merges; one "
                "standing in the pool was merged without it"
            )
        if entry.kind is None:
            problems.append(
                f"{entry.name}: a standing entry without a 'kind:' "
                "header — written before the Keep-a-Changelog "
                "category existed. Classify it: read its summary, "
                "name the kind of change it records (added, changed, "
                "deprecated, removed, fixed, security), and add the "
                "line to its header; an unclassified entry cannot "
                "be assembled"
            )
    ordered = sorted(
        (entry for entry in entries if not entry.unlabelled),
        key=lambda e: (e.label.major, e.label.minor, e.label.patch, e.name),
    )
    # The head standing before each distinct label, and whether
    # the step into that label is one the machinery assigns.
    head_before: dict[Version, Version | None] = {}
    lawful: dict[Version, bool] = {}
    head: Version | None = None
    index = 0
    while index < len(ordered):
        label = ordered[index].label
        group: list[Entry] = []
        while index < len(ordered) and ordered[index].label == label:
            group.append(ordered[index])
            index += 1
        head_before[label] = head
        if head is None:
            lawful[label] = True
            head = label
            continue
        lawful[label] = any(
            entry.reset == label
            or (entry.reset is None and apply_bump(head, entry.bump) == label)
            for entry in group
        )
        if lawful[label]:
            head = label
    for entry in ordered:
        label = entry.label
        if entry.reset is not None and entry.reset != label:
            problems.append(
                f"{entry.name}: the entry declares reset: {entry.reset} "
                f"but is named for {label} — a restart entry's label "
                "is its declared target, the one label the machinery "
                "never assigns over"
            )
        elif not lawful[label]:
            before = head_before[label]
            expected = apply_bump(before, entry.bump)
            problems.append(
                f"{entry.name}: a landed entry's label is the landing "
                f"step's assignment, not a hand-carried number — the "
                f"standing chain before this entry stands at {before}, "
                f"and this entry's {entry.bump} bump makes {expected} "
                f"the step it takes, so the entry is named "
                f"{expected}-{entry.slug}.md. Rename it to its step: "
                "the rename is the correction's whole content, its "
                "prose and bump byte-identical"
            )
    return problems
