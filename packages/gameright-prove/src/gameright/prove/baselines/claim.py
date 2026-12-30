from __future__ import annotations
from collections import Counter
from .baselinelines import _canon
from .claimedmap import _dupe_raise_record_problem
from .component import _raises_of
from .baselinecap import _recorded_paths


def _dupe_claim_problems(
    rel: str,
    ref: str,
    name: str,
    base_paths: list[str] | None,
    cur_paths: list[str],
    base_record: dict,
    cur_record: dict,
    anchor_record: dict | None = None,
    *,
    chain_record: dict | None = None,
) -> list[str]:
    """The base check's verdict on one dupe entry's claim (see
    _entry_base_problems, whose rules these are, for paths):
    the raise records standing on the change's entry against
    the move between the base's recorded paths and the claimed
    ones — append-only history, and added records chaining
    from the base's paths to the claimed paths, each with its
    reason stated and its issue named.

    With an anchor record standing (the entry's record at the
    change's merge base, issue #1243), the size rule's scoping
    applies in path form: the append-only leg judges the claim
    against the merge base's records, and the chain may start
    at any waypoint path-set the entry's standing records
    name, provided it chains continuously to the claim. The
    merge-up's own records stand in the append-only leg
    beside the claim's, as in the size rule (issue #2840):
    a record standing in the tree's records for the entry
    (chain_record — the entry's standing history, across
    its chained records and its standing claims alike)
    was banked after the claim was written, not removed
    by the change."""
    problems: list[str] = []
    base_raises = _raises_of(base_record)
    cur_raises = _raises_of(cur_record)
    scoped = anchor_record is not None
    anchor_raises = _raises_of(anchor_record) if scoped else []
    by_canon: dict[str, dict] = {}
    for record in anchor_raises + base_raises + cur_raises:
        if isinstance(record, dict):
            by_canon.setdefault(_canon(record), record)
    base_count = Counter(_canon(r) for r in base_raises)
    cur_count = Counter(_canon(r) for r in cur_raises)
    removed_count = (
        (
            Counter(_canon(r) for r in anchor_raises)
            - Counter(_canon(r) for r in _raises_of(chain_record or {}))
        )
        if scoped
        else base_count
    )
    for canon in (removed_count - cur_count).elements():
        record = by_canon.get(canon) or {}
        frm = record.get("from")
        frm_desc = " | ".join(frm) if isinstance(frm, list) else "no entry"
        to = record.get("to")
        to_desc = " | ".join(to) if isinstance(to, list) else "?"
        stood_at = (
            f"the merge base of this change and {ref}"
            if scoped
            else ref
        )
        problems.append(
            f"{rel}: the raise record ({name} "
            f"{frm_desc} -> {to_desc}) stood at "
            f"{stood_at} and was edited or removed — raise records are "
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

    def _path_key(paths) -> tuple | None:
        return tuple(sorted(paths)) if isinstance(paths, list) else None

    waypoints: set = set()
    if scoped:
        waypoints.add(_path_key(base_paths))
        waypoints.add(_path_key(_recorded_paths(anchor_record or {})))
        for record in base_raises + anchor_raises:
            if isinstance(record, dict):
                waypoints.add(_path_key(record.get("from")))
                waypoints.add(_path_key(record.get("to")))
    expected = base_paths
    covered = True
    for index, record in enumerate(added):
        why = _dupe_raise_record_problem(record)
        if why:
            problems.append(
                f"{rel}: the raise record added for {name} in "
                f"this change cannot stand: {why}"
            )
            covered = False
            break
        frm_list = _path_key(record.get("from"))
        if index == 0 and scoped:
            if frm_list not in waypoints:
                covered = False
                break
        elif frm_list != _path_key(expected):
            covered = False
            break
        expected = sorted(record.get("to") or [])
    if covered and expected != cur_paths:
        covered = False
    if not covered:
        frm_desc = (
            "no entry" if base_paths is None else " | ".join(base_paths)
        )
        problems.append(
            f"{rel}: {name} rose from {frm_desc} to "
            f"{' | '.join(cur_paths)} since {ref} with no raise "
            "record covering the move — record it in the same "
            "change (re-save with --allow-raise \"<reason>\" "
            "--raise-issue #<issue>), or resolve the duplicate "
            "instead"
        )
    return problems
