from __future__ import annotations
import json
from collections import Counter
from .baselinelines import _canon, _size_raise_record_problem
from .component import _raises_of


def _parse_size_records_text(
    text: str, rel: str
) -> tuple[dict[str, int] | None, dict[str, dict] | None, str]:
    """({path: bytes} | None, {path: record} | None, problem)
    for baseline text read from somewhere other than the tree
    (a git ref, for the base check). Dupe and component
    records are skipped — the base check judges size entries
    only, as the pawl did; anything else unreadable is a
    problem in plain words, on the loaders' reasoning."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        return None, None, f"the size baseline at {rel} could not be read: {exc}"
    if not isinstance(data, list):
        return None, None, (
            f"the size baseline at {rel} must be a JSON list of "
            '{"path", "bytes"} records, one per standing file'
        )
    entries: dict[str, int] = {}
    records: dict[str, dict] = {}
    for index, entry in enumerate(data):
        if isinstance(entry, dict) and "path" not in entry and (
            "dupe" in entry or "component" in entry
        ):
            continue
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("path"), str)
            or not entry.get("path")
            or not isinstance(entry.get("bytes"), int)
            or isinstance(entry.get("bytes"), bool)
        ):
            return None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"} record naming a file and its size'
            )
        entries[entry["path"]] = entry["bytes"]
        records[entry["path"]] = entry
    return entries, records, ""


def _entry_base_problems(
    rel: str,
    ref: str,
    path: str,
    base_bytes: int | None,
    cur_bytes: int,
    base_record: dict,
    cur_record: dict,
    *,
    rise_covered: bool = False,
) -> list[str]:
    """The base check's verdict on one size entry standing in
    the tree: its raise records against the move between the
    ref and now (see the section header for the rules).

    rise_covered is the component tier's coverage excuse
    (issue #2026): the caller has judged the rise covered by
    the standing claims' own records (_component_rise_covered),
    so the missing-pair problem — the ceremony's demand —
    does not stand. The append-only leg and the malformed-
    record leg are not the pair and stand untouched: a
    record that cannot stand, or one edited away, is judged
    on its own whatever covers the rise."""
    problems: list[str] = []
    base_raises = _raises_of(base_record)
    cur_raises = _raises_of(cur_record)
    by_canon: dict[str, dict] = {}
    for record in base_raises + cur_raises:
        if isinstance(record, dict):
            by_canon.setdefault(_canon(record), record)
    base_count = Counter(_canon(r) for r in base_raises)
    cur_count = Counter(_canon(r) for r in cur_raises)
    for canon in (base_count - cur_count).elements():
        record = by_canon.get(canon) or {}
        problems.append(
            f"{rel}: the raise record ({path} "
            f"{record.get('from')} -> {record.get('to')}) stood at "
            f"{ref} and was edited or removed — raise records are "
            "append-only while their entry stands; land a "
            "correction as a new record"
        )
    remaining = Counter(base_count)
    added: list = []
    for record in cur_raises:
        canon = _canon(record)
        if remaining[canon] > 0:
            remaining[canon] -= 1
        else:
            added.append(record)
    rose = base_bytes is None or cur_bytes > base_bytes
    if not rose:
        if added:
            problems.append(
                f"{rel}: a raise record was added to {path} in "
                f"this change, but the entry did not rise since "
                f"{ref} (it stands at {cur_bytes} bytes) — "
                "records land with their move, never ahead of it"
            )
        return problems
    expected = base_bytes
    covered = True
    for record in added:
        why = _size_raise_record_problem(record)
        if why:
            problems.append(
                f"{rel}: the raise record added for {path} in "
                f"this change cannot stand: {why}"
            )
            covered = False
            break
        if record.get("from") != expected:
            covered = False
            break
        expected = record.get("to")
    if covered and expected != cur_bytes:
        covered = False
    if not covered and not rise_covered:
        frm_desc = (
            "no entry" if base_bytes is None else f"{base_bytes} bytes"
        )
        problems.append(
            f"{rel}: {path} rose from {frm_desc} to {cur_bytes} "
            f"bytes since {ref} with no raise record covering "
            "the move — record it in the same change (re-save "
            "with --allow-raise \"<reason>\" --raise-issue "
            "#<issue>), or bring the file down instead"
        )
    return problems
