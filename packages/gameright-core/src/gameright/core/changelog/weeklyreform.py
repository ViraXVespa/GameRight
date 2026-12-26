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
from .versions import derive_version


def _weekly_reform_verdict(cs: ChangeSet) -> Verdict | None:
    """Judge a weekly re-form: a standing pool renamed whole to
    the names the weekly derivation computes (issue #1994).

    A repo adopting the weekly mode renames its standing pool to
    the scheme in one act — each entry to the name its own
    landing record derives (see ``_weekly_derived_names``,
    gathered into ``cs.base_derived`` over the base ref). That
    act is neither an ordinary change (it deletes entries) nor
    a release (CHANGELOG.md stands unchanged), so it is judged
    as its own shape, in the pool assignment's form (issue
    #857): the verdict is a recomputation, never a reading of
    the diff's own claims — the diff must be that derivation
    whole, every standing entry whose derived name differs
    renamed to it, contents byte-exact, slugs unchanged, the
    whole pool or none of it. The verdict judges the pool alone
    (issue #1996): paths outside the entry files — the
    declaration acts the adoption carries, a fix the renames
    force elsewhere in the tree — stand outside it and are
    judged by their own checks; the recomputation already names
    every pool removal that lacks its derived rename, so no
    protection stands on refusing them. An entry the history
    cannot date derives its standing name, so no rename of it
    is required and none is certified. A change set outside the
    shape's outline at all — a modification among the entries,
    no renames among them, no base ref or no epoch to recompute
    against — returns None, and the standing refusals speak for
    it. A stale-base re-form fails the same comparison (its
    names are no longer the derivation's over the moved base)
    and is cured by re-deriving on the moved base, inside the
    re-form's own PR.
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
    problems: list[str] = []
    expected = {
        old: new
        for old, new in cs.base_derived.items()
        if new != old
    }
    for old, new in sorted(expected.items()):
        if old not in deleted_names:
            problems.append(
                f"{old}: the weekly re-form the derivation computes "
                f"over the base ref renames this standing entry to "
                f"{new}, but this change does not carry the rename "
                "— a re-form renames the whole standing pool or "
                "none of it"
            )
        elif new not in added_names:
            problems.append(
                f"{old}: the re-form names it {new}, but this "
                "change does not carry the rename under that name "
                "— the re-form is the recomputation over "
                f"{cs.base_ref}, never the diff's own claim; "
                "re-derive on the moved base if the base has moved"
            )
    for name in sorted(deleted_names - set(expected)):
        problems.append(
            f"{name}: this change deletes a standing entry the "
            "weekly derivation does not rename — a re-form "
            "renames the standing pool, it deletes nothing else"
        )
    for name in sorted(added_names - set(expected.values())):
        problems.append(
            f"{name}: this change renames an entry to a name the "
            "weekly derivation over the base chain does not "
            "compute — the re-form is the recomputation over "
            f"{cs.base_ref}, never the diff's own claim"
        )
    if not problems:
        for old, new in sorted(expected.items()):
            before = cs.base_entry_texts.get(old)
            after = cs.pending_entry_texts.get(new)
            if before is None or after is None:
                problems.append(
                    f"{old}: the rename to {new} cannot be "
                    "certified byte-exact — one side's text could "
                    "not be read; a re-form is certified on the "
                    "entries' bytes, never on their names alone"
                )
            elif before != after:
                problems.append(
                    f"{old}: its contents changed under the rename "
                    f"to {new} — a re-form renames an entry, it "
                    "never edits one; the prose and bump stand "
                    "byte-identical"
                )
    version = derive_version(cs.base, cs.pending, cs.derivation)
    ships = any(entry.ship for entry in cs.pending) if cs.pending else None
    return Verdict(
        ok=not problems,
        mode="assignment",
        problems=problems,
        version=version,
        ships=ships,
        assigned=len(expected) if not problems else 0,
    )


