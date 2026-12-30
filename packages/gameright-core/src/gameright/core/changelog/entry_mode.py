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
from .changeset import ChangeSet
from .headings import UNRELEASED_REL
from .landinghead import _landing_head_problems, _landing_head_unnumbered
from .banned import _census_only_correction
from .release_scope import _format_only_correction
from .expectedlabel import chain_head, expected_label
from .versions import derive_version


def _entry_mode_problems(cs: ChangeSet, problems: list[str], renames, positions) -> None:
    """Entry-mode judgement of the change's own entry."""
    # The tree's recorded choice stands on (changelog/entries,
    # issue #1216): entry mode judges the change's entry — its
    # presence, its count, its label. A tree standing off
    # skips this whole block: the verdict's problems are the
    # gather's alone.
    if len(cs.touched) == 0:
        problems.append("no changelog entry: every change adds exactly one "
                        f"entry file in {UNRELEASED_REL}/")
    else:
        # The one-entry rule counts the change's own entries: the
        # files it adds, and corrections that change what a standing
        # entry declares or says. A correction that changes neither
        # — a format migration's, whose only delta against the base
        # read is a header the entry lacked (the kind: category's
        # classification, issue #850) — is not the change's entry;
        # it is the record being brought to the current format, and
        # it rides beside the change's own entry however many
        # standing entries the migration touches. The comparison
        # runs against the base side's own parse, so the carve-out
        # is verified, never claimed. A census correction stands
        # in the same form (issue #1900): a correction whose whole
        # summary delta is a declared banned class's words replaced
        # by the class's declared plain forms, verified token for
        # token against the base read and the tree's declaration
        # in design/word-ban.toml, rides beside the change's own
        # entry the same way — the record brought under a standing
        # ruling, not the change's own entry.
        base_by_name = {entry.name: entry for entry in cs.base_pending}
        counted: list[Entry] = []
        for entry in cs.touched:
            if entry.name in renames and renames[entry.name].unlabelled:
                # A standing working entry the landing act
                # numbered, claimed by the renames (GR #2325):
                # the pool's carried entry, not the change's
                # own, so the one-entry count does not read it
                # as a second entry. A labelled removal's rename
                # target keeps counting as it always has — that
                # correction is its change's entry.
                continue
            if entry.name in cs.added_names:
                counted.append(entry)
                continue
            base_entry = base_by_name.get(entry.name)
            if base_entry is None or not (
                _format_only_correction(base_entry, entry)
                or _census_only_correction(
                    base_entry, entry, cs.banned_classes)
            ):
                counted.append(entry)
        if len(counted) > 1:
            names = ", ".join(entry.name for entry in counted)
            problems.append(
                f"more than one changelog entry in one change: {names}"
            )
    for entry in cs.touched:
        if entry.name in cs.added_names and entry.name in cs.base_entry_names:
            problems.append(
                f"{entry.name}: filename collides with an entry already pending"
            )
    if cs.derivation == "sequential":
        for entry in cs.touched:
            if entry.name not in cs.added_names or entry.name in renames:
                continue  # a correction keeps its standing chain step
            expected = expected_label(cs.base, cs.base_pending, entry)
            if entry.unlabelled:
                # A versionless working entry claims no number, so
                # there is nothing to refuse: the check judges it by
                # its position-to-be — the step the landing step
                # will assign from the live chain when it lands
                # (#655) — and records that position on the verdict
                # for the handler to print. A chain that moves
                # before landing moves the position; the assignment
                # is computed at landing, from the chain standing
                # then, so no rename cycle can arise from it.
                positions[entry.name] = expected
                continue
            if entry.label != expected:
                # The refusal names the pool the chain was read from
                # (#564): a chain read from this tree cannot see
                # entries on other branches, and one read from a ref
                # cannot see entries on other unmerged branches —
                # either way the reader learns the derivation's
                # scope from the refusal itself, not per PR.
                if cs.base_ref:
                    scope = (
                        f" The chain was read from {cs.base_ref}, the "
                        "base this change is measured against; entries "
                        "on other unmerged branches are not in it and "
                        "renumber the chain when they land."
                    )
                else:
                    scope = (
                        " The chain was read from this tree's pool; "
                        "entries on other branches are not visible to "
                        "it — run the check with --base-ref <ref> to "
                        "judge against that ref's pool instead."
                    )
                problems.append(
                    f"{entry.name}: this changelog derives sequentially — "
                    f"each entry names the chain's next step. The pending "
                    f"chain stands at {chain_head(cs.base, cs.base_pending)}; "
                    f"this entry's {entry.bump} bump makes {expected}, so "
                    f"the entry must be named {expected}-{entry.slug}.md."
                    + scope
                )
    if cs.derivation == "labelled":
        for entry in cs.touched:
            if entry.name not in cs.added_names or entry.name in renames:
                continue  # a standing entry keeps its landed label
            # A labelled repo's new entry claims no number, whatever
            # name it carries — the versionless working name or a
            # label the authoring hand set down provisionally — so
            # there is nothing to refuse: the check judges it by its
            # position-to-be, the label the landing step assigns
            # from the standing chain when it lands (issue #761),
            # and records that position on the verdict for the
            # handler to print. A chain that moves before landing
            # moves the position; the assignment is computed at
            # landing, from the chain standing then, so no rename
            # cycle can arise from it — the cycle was the tax this
            # mode exists to end.
            positions[entry.name] = expected_label(
                cs.base, cs.base_pending, entry
            )
    if cs.derivation == "weekly":
        for entry in cs.touched:
            if entry.name not in cs.added_names or entry.name in renames:
                continue  # a standing entry keeps its landed label
            # A weekly entry rides in its change unnumbered, and
            # the check judges its form only — never its number
            # (GR #2027, the Author's division: CI makes sure the
            # change conforms to the merge; the merge act does
            # the generation). The count is assigned at the
            # merge, in landing order, from the merged chain
            # (doc changelog land --merged), so there is no
            # position-to-be to record and no carried count to
            # collide: a number carried in the change is an
            # allocation made in-branch against a moving base,
            # and it is refused as a form problem, naming the
            # working name the entry must carry. The collision
            # refusal this replaces (issue #2067) policed the
            # doubled count the branch-side assignment made
            # possible; under assignment at the merge the state
            # it policed cannot form. The one head where a
            # carried count is judged — by recomputation, never
            # by its claim — is the landing head (GR #2306),
            # where the shape in landinghead.py speaks; on
            # every other head the form refusal below stands.
            if entry.reset is not None:
                problems.append(
                    f"{entry.name}: the weekly scheme carries "
                    "no reset declarations — a version line "
                    "under it restarts by a new epoch declared "
                    "in changelog/epoch, never by an entry"
                )
                continue
            if not entry.unlabelled:
                landing = (
                    _landing_head_problems(cs, entry)
                    if cs.head_contains_base
                    else None
                )
                if landing is not None:
                    problems.extend(landing)
                    continue
                problems.append(
                    f"{entry.name}: a weekly entry rides in its "
                    "change under the versionless working name "
                    f"next-{entry.slug}.md — its count is "
                    "assigned at the merge, in landing order, "
                    "from the merged chain (doc changelog land "
                    "--merged), and a number carried in the "
                    "change is an allocation made in-branch "
                    "against a moving base. Rename the entry to "
                    f"next-{entry.slug}.md: the rename is the "
                    "correction's whole content, its prose and "
                    "bump byte-identical"
                )
    if cs.derivation == "weekly" and cs.head_contains_base:
        # The landing head's other half (DD #3131): the
        # loop above judges the numbers a change carries;
        # a subject the merge act will number that still
        # stands under its working name is the expected
        # state at the tip — the assignment stands at the
        # merge — and is judged here against the number
        # the merge act will assign, recorded as its
        # position-to-be, in landinghead.py's
        # recomputation. On every other head the working
        # name is the entry's lawful ride and no judgment
        # stands.
        unnumbered = _landing_head_unnumbered(cs, positions)
        if unnumbered:
            problems.extend(unnumbered)
    if cs.derivation == "pooled":
        for entry in cs.touched:
            if entry.name not in cs.added_names or entry.name in renames:
                continue  # a correction keeps its standing name
            if not entry.unlabelled:
                continue  # a labelled entry names the pool's
                # version in the standing form; the versionless
                # ride is the gap this block judges (issue #2128)
            # A pooled entry rides versionless like a sequential
            # one (issue #2128): it claims no number, so there is
            # nothing to refuse — the check judges it by its
            # derived position, the one version the pool as it
            # will stand derives, and records that position on
            # the verdict for the handler to print. The pool
            # assignment renames it with that version when the
            # assignment runs, computed over the pool standing
            # then, so a pool that moves before the assignment
            # moves the position with it — no hand copy of the
            # derivation is ever the author's to make or keep.
            derived = derive_version(cs.base, cs.pending, cs.derivation)
            if derived is not None:
                positions[entry.name] = derived
