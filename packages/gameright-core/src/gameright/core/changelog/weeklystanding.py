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


def standing_weekly_problems(entries: list[Entry]) -> list[str]:
    """Judge a weekly pool's standing labels on a landed tree.

    The local check's half of the weekly mode (issue #1994): in
    flight no label is judged, so the standing record is judged
    here, where it stands. The scheme the labels are held against
    is the calendar's own arithmetic, readable from the pool
    alone: every label stands on the scheme's line (``0.<week>.
    <count>``, week from 1), and within each week the counts
    stand contiguous from 1 — no gap, no duplicate — because the
    merge act assigns each count exactly once, from the merged
    chain. A label outside the scheme, a count taken twice, and
    a count no entry stands under are each a hand-carried number
    standing where an assignment belongs, and are named. A
    versionless working entry standing in the pool was merged
    without its merge act, and is named the same way the
    release scope names one; an entry carrying a ``reset:``
    declaration stands outside the scheme, which restarts its
    line by a new epoch, never by an entry; an entry standing
    without a ``kind:`` header is named here too, as the
    labelled judge names it. Pure: entries in, problem strings
    out.
    """
    problems: list[str] = []
    for entry in entries:
        if entry.unlabelled:
            problems.append(
                f"{entry.name}: a versionless working entry standing "
                "in the pool — its number is assigned by the merge "
                "act (doc changelog land --merged) on the merged "
                "tree; one standing unassigned in the pool is an "
                "assignment the merge act has not performed"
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
        if entry.reset is not None:
            problems.append(
                f"{entry.name}: the entry declares reset: "
                f"{entry.reset} — the weekly scheme carries no "
                "reset declarations; its line restarts by a new "
                "epoch declared in changelog/epoch, never by an "
                "entry"
            )
    labelled = [entry for entry in entries if not entry.unlabelled]
    for entry in labelled:
        label = entry.label
        if label.major != 0 or label.minor < 1:
            problems.append(
                f"{entry.name}: the label {label} stands outside "
                "the weekly scheme — a weekly label reads "
                "0.<week>.<count>, its week from 1, assigned by "
                "the merge act from the entry's landing date; "
                "a number outside the scheme is a hand-carried "
                "number standing where an assignment belongs"
            )
    weeks: dict[int, list[Entry]] = {}
    for entry in labelled:
        if entry.label.major == 0 and entry.label.minor >= 1:
            weeks.setdefault(entry.label.minor, []).append(entry)
    for week, group in sorted(weeks.items()):
        ordered = sorted(
            group, key=lambda e: (e.label.patch, e.name)
        )
        expected = 1
        seen: set[int] = set()
        for entry in ordered:
            count = entry.label.patch
            if count in seen:
                problems.append(
                    f"{entry.name}: the count 0.{week}.{count} "
                    "stands taken by another entry in week "
                    f"{week} — the merge act assigns each "
                    "count in a week exactly once, from the merged "
                    "chain; two entries under one count are a "
                    "collision no merge act computed"
                )
                continue
            seen.add(count)
            if count > expected:
                missing = ", ".join(
                    f"0.{week}.{c}" for c in range(expected, count)
                )
                problems.append(
                    f"{entry.name}: week {week}'s counts jump "
                    f"from 0.{week}.{expected - 1} to "
                    f"0.{week}.{count} — {missing} stand(s) "
                    "unassigned in the record; a weekly pool's "
                    "counts stand contiguous from 1, each the "
                    "merge act's assignment at its landing"
                )
            expected = max(expected, count + 1)
    return problems
