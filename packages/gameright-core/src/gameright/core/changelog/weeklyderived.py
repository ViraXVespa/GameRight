from __future__ import annotations
from datetime import datetime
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
    week_number,
)
from .gitread import _git_text
from .headings import UNRELEASED_REL


def _weekly_derived_names(
    root: Path, base_ref: str, base_entries: list[Entry], epoch: date
) -> dict[str, str]:
    """Each base entry's weekly name, derived from the base ref's
    own history (issue #1994): an entry's landing is the
    first-parent commit that added its file — an entry that
    arrived under another name is followed through the rename
    records to its original add — its date is that commit's date
    as the commit itself states it (the wall date in the offset
    it carries), its week the span that date falls in under the
    epoch, and its count its order among the week's landings
    (first-parent order; entries landing in one commit in
    filename order, the landing step's own convention). An entry
    whose landing the history cannot date maps to its standing
    name: the re-form judge requires no rename of it and refuses
    one, since a name it cannot recompute is not its to certify.
    A history git cannot read maps every entry the same way —
    the re-form shape then never certifies, and the standing
    refusals speak for the change."""
    by_name = {entry.name: entry for entry in base_entries}
    derived = {entry.name: entry.name for entry in base_entries}
    resolved = _weekly_landing_records(root, base_ref, base_entries)
    counts: dict[int, int] = {}
    ordered = sorted(
        resolved.items(), key=lambda item: (item[1][0], item[0])
    )
    for name, (_index, stamp) in ordered:
        try:
            day = datetime.fromisoformat(stamp).date()
            week = week_number(epoch, day)
        except (ValueError, EntryError):
            continue
        counts[week] = counts.get(week, 0) + 1
        derived[name] = f"0.{week}.{counts[week]}-{by_name[name].slug}.md"
    return derived


def _weekly_landing_indices(
    root: Path, base_ref: str, base_entries: list[Entry]
) -> dict[str, int]:
    """Each datable base entry's landing position: the index of
    its landing commit in the base ref's first-parent order
    (issue #2069), from the same walk ``_weekly_derived_names``
    derives names from. An entry whose landing the history
    cannot date is absent from the map — its derived name is its
    standing name, which is also what a dated entry standing
    exactly at its derived position reads as, so the derived
    map alone cannot state datability; this map can."""
    return {
        name: index
        for name, (index, _stamp) in _weekly_landing_records(
            root, base_ref, base_entries
        ).items()
    }


def order_by_landing(
    entries: list[Entry], landing: dict[str, int]
) -> list[Entry]:
    """The one ordering for a weekly assignment (issue #2129):
    the subjects sort by their landing position — the index
    of their landing commit in the first-parent walk the
    history derivation reads — with the filename breaking ties
    (entries landing in one commit take their counts in
    filename order, the derivation's own convention); a
    subject the walk cannot date sorts after every dated
    subject, in filename order. The merge act (its walk over
    the merged tree's HEAD), the pool assignment verdict (the
    gather's ``base_landing``) and the landing-head
    recomputation (base subjects by ``base_landing``; the
    change's own entries undatable from the base walk, in the
    tail) all compute this one ordering through this one
    function, so the act and the check cannot assign
    different counts to one pool."""
    return sorted(
        entries,
        key=lambda entry: (
            entry.name not in landing,
            landing.get(entry.name, 0),
            entry.name,
        ),
    )


def _weekly_landing_records(
    root: Path, base_ref: str, base_entries: list[Entry]
) -> dict[str, tuple[int, str]]:
    """Each base entry's landing record — (first-parent commit
    index in chronological order, the commit's stated stamp) —
    for the entries the base ref's history can date: an entry's
    landing is the first-parent commit that added its file, an
    entry that arrived under another name followed through the
    rename records to its original add. A history git cannot
    read dates nothing."""
    adds = _git_text(
        root, "log", base_ref, "--first-parent",
        "--diff-merges=first-parent", "--diff-filter=A",
        "--format=COMMIT%x09%cI", "--name-only", "--",
        UNRELEASED_REL + "/",
    )
    if adds is None:
        return {}
    commits: list[tuple[str, list[str]]] = []
    current: tuple[str, list[str]] | None = None
    for line in adds.splitlines():
        if line.startswith("COMMIT\t"):
            current = (line.split("\t", 1)[1], [])
            commits.append(current)
        elif line.strip() and current is not None:
            current[1].append(line.rsplit("/", 1)[-1])
    landing: dict[str, tuple[int, str]] = {}
    for index, (stamp, names) in enumerate(reversed(commits)):
        for name in sorted(names):
            if name not in landing:
                landing[name] = (index, stamp)
    renames_raw = _git_text(
        root, "log", base_ref, "--first-parent",
        "--diff-merges=first-parent", "--diff-filter=R", "-M",
        "--format=COMMIT%x09%cI", "--name-status", "--",
        UNRELEASED_REL + "/",
    )
    renames: dict[str, str] = {}
    if renames_raw is not None:
        for line in renames_raw.splitlines():
            if line.startswith("R"):
                parts = line.split("\t")
                if len(parts) == 3:
                    renames.setdefault(
                        parts[2].rsplit("/", 1)[-1],
                        parts[1].rsplit("/", 1)[-1],
                    )
    resolved: dict[str, tuple[int, str]] = {}
    for entry in base_entries:
        name = entry.name
        if name in landing:
            resolved[name] = landing[name]
            continue
        seen = name
        guard = 0
        while seen in renames and renames[seen] != seen and guard < 100:
            seen = renames[seen]
            guard += 1
            if seen in landing:
                resolved[name] = landing[seen]
                break
    return resolved


