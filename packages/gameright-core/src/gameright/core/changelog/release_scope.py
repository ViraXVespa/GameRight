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


def _release_pending_scope(
    cs: ChangeSet, expected: Version | None, restart: Version | None,
    problems: list[str],
) -> tuple[int, list[str]]:
    """Judge a release's leftover entries against its version (#152).

    Vira's ruling (2026-12-13): a release requires only its own
    version's entries be clear — entries labelled for a later version
    are the labelled next pool and may sit in the pool during the
    release. A leftover entry's version is the one it declares for
    itself (``declared_version``: its reset target, else its label).
    An entry declaring the release's version or an earlier one blocks:
    it belongs to this release or to a pool already gone — in a
    sequential repo an earlier label is a step on the chain this
    release takes, in a pooled repo a stale label from an earlier
    pool — and either way it is named, never silently tolerated. Two
    exceptions keep the whole-pool rule: a restart, which redraws the
    version line so no label reads as "later" across it, and a
    release that names no version, where there is nothing to scope
    against. Leftover entries whose reset declarations conflict
    declare no single version at all; that fails plainly rather than
    passing as a next pool.

    A reset at or above the base is neither exception: it is a
    **named release** — the declaration by which a releaser-named
    version (issue #1192) reaches this check — and it steps the
    standing line forward without redrawing it, so the whole-pool
    rule's rationale does not reach it. There the pending entries
    partition by their ``ship`` flag (issue #1212): an entry
    carrying ``ship: no`` is **held** — it ships nothing to the
    tools' consumers, so a release is not obliged to take it; it
    stands in the pool under its flag until the release it belongs
    to takes it, and this judge returns its name as held rather
    than naming it pending. An unshipped ``ship: yes`` leftover
    still blocks, whole-pool: the release's substance may not be
    left behind. The scoping holds only in this branch — a release
    that names no version judges ``ship: no`` leftovers like any
    other, under the whole-pool rule above, and across a line
    restart the whole-pool rule stands for every leftover.

    Returns (tolerated, held_names): the count of tolerated
    (later-version) entries, and the names of the held ones.
    """
    if not cs.pending:
        return 0, []
    try:
        declared_reset(cs.pending)
    except EntryError as exc:
        problems.append(f"the pending entries' restart declarations conflict: {exc}")
        return 0, []
    if restart is not None and (
        (restart.major, restart.minor, restart.patch)
        >= (cs.base.major, cs.base.minor, cs.base.patch)
    ):
        held = [entry for entry in cs.pending if not entry.ship]
        rest = [entry for entry in cs.pending if entry.ship]
        if rest:
            names = ", ".join(entry.name for entry in rest)
            problems.append(
                f"a release leaves no entries pending, but found: {names}"
            )
        return 0, [entry.name for entry in held]
    if restart is not None or expected is None:
        names = ", ".join(entry.name for entry in cs.pending)
        problems.append(f"a release leaves no entries pending, but found: {names}")
        return 0, []

    unlabelled = [entry for entry in cs.pending if entry.unlabelled]
    if unlabelled:
        names = ", ".join(entry.name for entry in unlabelled)
        problems.append(
            f"a release assembles numbered entries, but found "
            f"versionless working entries pending: {names} — a "
            "working entry's number is assigned by its landing step "
            "(doc changelog land) before it merges; one standing in "
            "the pool was merged without it"
        )

    def at_or_before(entry: Entry) -> bool:
        declared = declared_version(entry)
        if declared is None:
            return False  # already named above; it scopes as no version
        return (declared.major, declared.minor, declared.patch) <= (
            expected.major, expected.minor, expected.patch,
        )

    blocking = [entry for entry in cs.pending if at_or_before(entry)]
    if blocking:
        names = ", ".join(entry.name for entry in blocking)
        problems.append(
            f"a release leaves no entries pending that declare {expected} "
            f"or an earlier version, but found: {names}"
        )
    return len(cs.pending) - len(blocking) - len(unlabelled), []


def _format_only_correction(base_entry: Entry, entry: Entry) -> bool:
    """True when a corrected entry differs from its base read only
    in header completeness: every declaration the base entry made
    — bump, ship, reset, label, summary — stands identical, and
    the category is either unchanged or newly declared against a
    base that carried none. A correction that re-declares the
    category, or moves any declaration or the summary, is a
    content change and counts as the change's own entry."""
    return (
        entry.bump == base_entry.bump
        and entry.ship == base_entry.ship
        and entry.reset == base_entry.reset
        and entry.label == base_entry.label
        and entry.summary == base_entry.summary
        and (base_entry.kind is None or entry.kind == base_entry.kind)
    )
