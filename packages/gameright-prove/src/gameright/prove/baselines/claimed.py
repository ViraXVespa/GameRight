from __future__ import annotations
from collections import Counter
from .baselinelines import _canon, _size_raise_record_problem
from .component import _raises_of


def _claimed_entry_problems(
    rel: str,
    ref: str,
    path: str,
    base_bytes: int | None,
    cur_bytes: int,
    base_record: dict,
    cur_record: dict,
    anchor_bytes: int | None,
    anchor_record: dict,
    *,
    rise_covered: bool = False,
    chain_record: dict | None = None,
) -> list[str]:
    """The change judgement's scoped verdict on one size
    entry's claim (issue #1243): _entry_base_problems' rules
    with the two legs that taxed the base's own movement
    re-anchored. The append-only leg judges the claim against
    the records that stood at the change's merge base — a
    record the base gained after the merge base is the
    landing's, not the claim's, while a record that stood at
    the merge base and is missing from the claim remains the
    pardon problem. The merge-up's own records stand in that
    leg beside the claim's (issue #2840): where the change
    has merged the ref up, the merge base stands past the
    claim's writing, and a record the base banked between
    the writing and the merge-up stands in the tree's
    records for the entry (chain_record — the entry's
    standing history, gathered across its chained records
    and its standing claims alike: a banking landing's
    claims stand on the base unchained until a landing act
    chains them, and their raises are standing history
    exactly as the chain's are) though the claim's snapshot
    predates it; removed by nobody, it is not the claim's
    to carry. A record standing in neither the claim nor
    the entry's standing history was removed or restated
    away by the change, and the refusal stands. The chain
    leg accepts a chain that starts
    at any waypoint of the entry's own recorded history — the
    value at the ref, the value at the merge base, or any
    from/to the standing records name — provided the claim's
    added records chain continuously from there to the
    claimed value; every byte of the claim's move stays
    recorded, and what stops being taxed is the base's own
    declared movement between the merge base and the ref.

    rise_covered carries the component tier's coverage
    excuse (issue #2026), as in _entry_base_problems: the
    missing-pair problem does not stand where the caller
    has judged the rise covered by the standing claims'
    own records; the append-only and malformed-record
    legs stand untouched."""
    problems: list[str] = []
    base_raises = _raises_of(base_record)
    anchor_raises = _raises_of(anchor_record)
    cur_raises = _raises_of(cur_record)
    by_canon: dict[str, dict] = {}
    for record in anchor_raises + base_raises + cur_raises:
        if isinstance(record, dict):
            by_canon.setdefault(_canon(record), record)
    anchor_count = Counter(_canon(r) for r in anchor_raises)
    cur_count = Counter(_canon(r) for r in cur_raises)
    chain_count = Counter(
        _canon(r) for r in _raises_of(chain_record or {})
    )
    for canon in (anchor_count - cur_count - chain_count).elements():
        record = by_canon.get(canon) or {}
        problems.append(
            f"{rel}: the raise record ({path} "
            f"{record.get('from')} -> {record.get('to')}) stood at "
            f"the merge base of this change and {ref} and was "
            "edited or removed — raise records are append-only "
            "while their entry stands; land a correction as a "
            "new record"
        )
    base_count = Counter(_canon(r) for r in base_raises)
    remaining = Counter(base_count)
    added: list = []
    for record in cur_raises:
        canon = _canon(record)
        if remaining[canon] > 0:
            remaining[canon] -= 1
        else:
            added.append(record)
    waypoints: set = {base_bytes, anchor_bytes}
    for record in base_raises + anchor_raises:
        if isinstance(record, dict):
            waypoints.add(record.get("from"))
            waypoints.add(record.get("to"))
    expected = None
    covered = True
    for index, record in enumerate(added):
        why = _size_raise_record_problem(record)
        if why:
            problems.append(
                f"{rel}: the raise record added for {path} in "
                f"this change cannot stand: {why}"
            )
            covered = False
            break
        if index == 0:
            if record.get("from") not in waypoints:
                covered = False
                break
        elif record.get("from") != expected:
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
