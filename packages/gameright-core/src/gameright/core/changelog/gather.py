from __future__ import annotations
from pathlib import Path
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
from .headings import CHANGELOG_REL, UNRELEASED_REL, _normalize, _read_changelog, changelog_versions, unreleased_bullets
from .changeset import ChangeSet, _is_entry_path, _own_problem
from .gitread import _base_pool, _git_show_batch, _package_version, git_tags
from .banned import _load_banned_classes
from .versions import base_from, parse_diff


def gather_changeset(
    root: Path, diff_text: str, base_ref: str | None
) -> ChangeSet:
    """Build a ChangeSet from a name-status diff plus the tree at root.

    With ``base_ref``, base-side data (pending entry names and contents,
    the base CHANGELOG.md) is read from that git ref; without it, the
    working tree stands in for the base, which still catches malformed
    entries and missing-entry changes on a plain checkout. A base_ref
    git cannot resolve raises EntryError: an unreadable ref must not
    silently stand in as an empty base.
    """
    pairs = parse_diff(diff_text)
    entry_pairs = [(status, path) for status, path in pairs if _is_entry_path(path)]
    other_paths = [
        path
        for _status, path in pairs
        if not _is_entry_path(path) and path != CHANGELOG_REL
    ]
    unreleased = root / UNRELEASED_REL
    # The mode is the new tree's declaration: a change that switches
    # the repo's mode is judged under the mode it leaves standing.
    # The pool is loaded under it, so a versionless working name is
    # an entry only where the mode gives it meaning (#655).
    derivation, mode_problem = read_mode(unreleased.parent)
    # The entries requirement is the new tree's declaration too
    # (issue #1216): the verdict judges the change under the
    # requirement the tree it lands in records.
    entries_required, entries_problem = read_entries_toggle(unreleased.parent)
    # The gather loads the pool under two jurisdictions (issue
    # #872). The corpus the verdict derives over is read under
    # the standing-record tolerance — the read _base_pool gives
    # the base side — so a standing entry written before a header
    # existed STANDS in the pool (kind None) instead of dropping
    # out of the parsed projection. The strict load is taken too,
    # for its problems alone: a problem the strict load names for
    # an entry the change itself writes seeds the verdict, as it
    # always has; a problem it names for any other entry is a
    # finding about the standing corpus, carried separately as
    # standing_problems — exactly what the landed-tree check (the
    # strict load, on the tree where the corpus stands) would
    # name, reported beside the verdict and never inherited into
    # it. A strictness change therefore binds the entries written
    # after it lands; the corpus it lands over is judged where it
    # stands, not retroactively in every open change.
    pending, _tolerant_problems = load_entries(
        unreleased, derivation, require_kind=False
    )
    strict_entries, strict_problems = load_entries(unreleased, derivation)
    own_names = {
        path.rsplit("/", 1)[-1]
        for status, path in entry_pairs
        if status in ("A", "M")
    } - {"README.md"}

    problems = [p for p in strict_problems if _own_problem(p, own_names)]
    standing_problems = [p for p in strict_problems if not _own_problem(p, own_names)]
    if mode_problem:
        problems.append(mode_problem)
    if entries_problem:
        problems.append(entries_problem)
    if own_names:
        # The change's own entries stand in the pool as their
        # strict parses (the tolerant read of a kind-less own
        # entry must not soften what the verdict derives over),
        # and an own entry the strict load refused does not stand
        # at all — its problem above already speaks for it.
        strict_by_name = {entry.name: entry for entry in strict_entries}
        pending = [
            strict_by_name.get(entry.name, entry)
            for entry in pending
            if entry.name not in own_names or entry.name in strict_by_name
        ]
    diff_added = {
        path.rsplit("/", 1)[-1]
        for status, path in pairs
        if status == "A" and _is_entry_path(path)
    }

    base_names: set[str] = set()
    base_entries: list[Entry] = []
    base_changelog = ""
    if base_ref:
        # An unreadable base ref would silently empty the base
        # side (no base entries, no base changelog) and change the
        # verdict's inputs; refuse instead, like an unreadable
        # --range.
        base_names, base_entries, base_changelog, base_problems = _base_pool(
            root, base_ref
        )
        problems.extend(base_problems)
    else:
        # No base ref: the tree stands in for the base, minus what the
        # diff itself adds (those names cannot "collide" with themselves).
        base_names = {entry.name for entry in pending} - diff_added
        base_entries = [e for e in pending if e.name in base_names]
        changelog_path = root / CHANGELOG_REL
        if changelog_path.is_file():
            base_changelog = _read_changelog(changelog_path)

    touched: list[Entry] = []
    added_names: set[str] = set()
    removed: list[Entry] = []
    changelog_changed = False
    pending_by_name = {entry.name: entry for entry in pending}
    base_by_name = {entry.name: entry for entry in base_entries}
    for status, path in pairs:
        if path == CHANGELOG_REL and status in ("A", "M", "D"):
            changelog_changed = True
        if not _is_entry_path(path):
            continue
        name = path.rsplit("/", 1)[-1]
        if status in ("A", "M") and name in pending_by_name:
            touched.append(pending_by_name[name])
            if status == "A":
                added_names.add(name)
        elif status == "D" and name in base_by_name:
            removed.append(base_by_name[name])
    # A name that is both at base and deleted was not also "touched".
    removed_names = {entry.name for entry in removed}
    touched = [entry for entry in touched if entry.name not in removed_names]

    # Migration bridge: an added entry whose summary is one of the base
    # changelog's own Unreleased bullets is an existing record moving
    # into an entry file, not a new change's entry. This can only fire
    # while a legacy Unreleased section exists at the base.
    legacy = set(unreleased_bullets(base_changelog))
    migrated: list[Entry] = []
    if legacy:
        kept: list[Entry] = []
        for entry in touched:
            if entry.name in added_names and _normalize(entry.summary) in legacy:
                migrated.append(entry)
            else:
                kept.append(entry)
        touched = kept

    # The raw texts a pool assignment's byte-exactness is judged on
    # (#857): the deleted entries' texts at the base (one batched read,
    # paid only when a change deletes entries at all) and the touched
    # entries' texts in the new tree. A text git or the disk cannot
    # produce is simply absent — the assignment judge reads an absent
    # text as an uncertifiable rename and refuses, never as a match.
    base_entry_texts: dict[str, str] = {}
    if base_ref and removed:
        removed_texts = _git_show_batch(
            root,
            base_ref,
            [f"{UNRELEASED_REL}/{entry.name}" for entry in removed],
        )
        base_entry_texts = {
            entry.name: removed_texts[f"{UNRELEASED_REL}/{entry.name}"]
            for entry in removed
            if removed_texts[f"{UNRELEASED_REL}/{entry.name}"] is not None
        }
    pending_entry_texts: dict[str, str] = {}
    # The texts are read for every entry path the diff adds or modifies,
    # straight from the tree — never only for the entries that parsed.
    # The pool-assignment judge (issue #857) weighs a rename target's
    # bytes whether or not the entry parses under the header rules of
    # the day: a standing entry written before a header existed (the
    # kind: category, issue #850) drops out of the parsed pool, and a
    # judge fed only the parsed projection would refuse the exact
    # assignment it exists to certify (issue #861).
    text_names = {entry.name for entry in touched} | {
        path.rsplit("/", 1)[-1]
        for status, path in entry_pairs
        if status in ("A", "M")
    }
    for name in text_names:
        try:
            pending_entry_texts[name] = (unreleased / name).read_text(
                encoding="utf-8"
            )
        except (OSError, UnicodeDecodeError):
            continue

    changelog_path = root / CHANGELOG_REL
    new_text = _read_changelog(changelog_path) if changelog_path.is_file() else ""
    base, _source = base_from(git_tags(root), base_changelog)
    return ChangeSet(
        touched=touched,
        added_names=added_names,
        migrated=migrated,
        removed=removed,
        pending=pending,
        base_entry_names=base_names,
        changelog_changed=changelog_changed,
        new_versions=changelog_versions(new_text),
        base_versions=changelog_versions(base_changelog),
        base=base,
        version_file=_package_version(root),
        problems=problems,
        derivation=derivation,
        base_pending=base_entries,
        banned_classes=_load_banned_classes(root),
        base_ref=base_ref,
        entry_pairs=entry_pairs,
        other_paths=other_paths,
        base_entry_texts=base_entry_texts,
        pending_entry_texts=pending_entry_texts,
        standing_problems=standing_problems,
        entries_required=entries_required,
    )
