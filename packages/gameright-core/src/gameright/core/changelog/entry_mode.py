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
from .banned import _census_only_correction
from .release_scope import _format_only_correction
from .expectedlabel import chain_head, expected_label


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
            # A weekly repo's new entry claims no number, as a
            # labelled repo's does: the check judges it by its
            # position-to-be — the label the landing step would
            # assign today against the standing chain — and
            # records that position on the verdict. The count
            # is computed at landing, from the chain standing
            # then, so a landing ahead of this one in the same
            # week moves the position and no rename cycle can
            # arise from it (issue #1994).
            if entry.reset is not None:
                problems.append(
                    f"{entry.name}: the weekly scheme carries "
                    "no reset declarations — a version line "
                    "under it restarts by a new epoch declared "
                    "in changelog/epoch, never by an entry"
                )
                continue
            if not entry.unlabelled:
                # A carried label the base pool already holds under
                # another entry is not a position-to-be but a
                # collision (issue #2067): two branches derived one
                # count off one chain head, the first has landed,
                # and this branch's merge-up carried its count into
                # a pool that now holds it — merged, the change
                # lands the count twice. The standing judge names
                # a doubled count only on the landed tree, after
                # the second merge has written it, so the diff
                # check names it here, where the merge can still
                # be refused, and prescribes the cure: the landing
                # step re-run against the current base, which
                # re-derives the count from the live chain. A label
                # the base does not hold, and a versionless working
                # name, claim nothing the base can contradict and
                # judge by position-to-be as they always have.
                holder = next(
                    (
                        other
                        for other in cs.base_pending
                        if other.name != entry.name
                        and other.label == entry.label
                    ),
                    None,
                )
                if holder is not None:
                    problems.append(
                        f"{entry.name}: the count {entry.label} "
                        "this entry carries already stands taken "
                        f"in the base pool by {holder.name} — two "
                        "branches derived one count off one chain "
                        "head and the first has landed, so this "
                        "change would land the count twice. Re-run "
                        "the landing step (doc changelog land) "
                        "against the current base: it re-derives "
                        "the count from the live chain and renames "
                        "this entry to the name it assigns"
                    )
            if cs.epoch is not None:
                positions[entry.name] = expected_label(
                    cs.base, cs.base_pending, entry,
                    mode="weekly", epoch=cs.epoch, today=cs.today,
                )
