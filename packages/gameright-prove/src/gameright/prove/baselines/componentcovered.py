from __future__ import annotations
from .baselinecap import _recorded_paths
from .baselineform import _recorded_size


def _component_rise_covered(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    name: str,
    frm: int,
    to: int,
    measured: dict[str, int] | None,
    members: list[str] | None,
) -> bool:
    """Whether a component's landing rise (from the
    greatest total any version claimed, to the merged
    tree's measured total) is covered by the claims' own
    records (issue #1286): every byte of it already
    recorded as some version's claim, so the composition
    needs no raise pair of its own.

    Coverage is judged per member file the owning check
    names. A member standing in some version's size
    records is covered when the merged tree stands it at
    or under the greatest size any version claimed for
    it. The members standing in no version's records —
    files no tier recorded, whose sizes the claims state
    only inside the component totals themselves — are
    covered when their merged total stands no larger
    than the share they held in the fullest claim's
    total: that claim's total less its recorded members'
    greatest claims (an overstatement of the recorded
    share, so the share left to the unrecorded members
    is understated — every approximation errs toward
    refusal). A rise any part of which the claims do not
    cover is not covered, and refuses for a pair as
    before. Unjudged where the save names no members or
    no measurements: coverage is a claim the derivation
    states only on evidence."""
    if measured is None or members is None:
        return False
    greatest: dict[str, int] = {}
    for sizes, _dupes, _comps in claims:
        for path, record in sizes.items():
            size = _recorded_size(record)
            if size is not None:
                greatest[path] = max(size, greatest.get(path, size))
    recorded = [path for path in members if path in greatest]
    for path in recorded:
        if measured.get(path, 0) > greatest[path]:
            return False
    primary: dict[str, dict] | None = None
    primary_pref = -1
    for order, (sizes, _dupes, comps) in enumerate(claims):
        record = comps.get(name)
        if record is None or _recorded_size(record) != frm:
            continue
        pref = (0, 2, 1)[order]
        if pref > primary_pref:
            primary, primary_pref = sizes, pref
    if primary is None:
        return False
    recorded_share = 0
    for path in recorded:
        record = primary.get(path)
        size = _recorded_size(record) if record is not None else None
        recorded_share += size if size is not None else greatest[path]
    merged_recorded = sum(measured.get(path, 0) for path in recorded)
    unrecorded_merged = to - merged_recorded
    unrecorded_share = frm - recorded_share
    return unrecorded_merged <= max(0, unrecorded_share)


def _claims_component_totals(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
) -> dict[str, int]:
    """{component: bytes} — the totals a landing derivation
    carries forward when the save owns no components (a
    caller that judges none, as the Godot cap does): each
    component any version recorded, at the greatest total
    any version recorded for it. A record whose size cannot
    be read carries nothing — the strict loaders refuse
    such a file before any derivation stands on it."""
    totals: dict[str, int] = {}
    for _sizes, _dupes, comps in claims:
        for name, record in comps.items():
            size = _recorded_size(record)
            if size is not None:
                totals[name] = max(size, totals.get(name, size))
    return totals


def _landing_dupe_moves(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    dupes: dict[str, list[str]],
) -> list[tuple[str, list[str] | None, list[str]]]:
    """[(basename, from, to)] — the dupe half of the landing
    moves: every measured dupe no version recorded, and every
    dupe standing at paths beyond the union of the paths any
    version recorded for it (from is that union)."""
    moves: list[tuple[str, list[str] | None, list[str]]] = []
    for base in sorted(dupes):
        records = [
            dupe_records[base]
            for _sizes, dupe_records, _comps in claims
            if base in dupe_records
        ]
        if not records:
            moves.append((base, None, sorted(dupes[base])))
            continue
        recorded = [_recorded_paths(record) for record in records]
        if any(paths is None for paths in recorded):
            continue
        claimed: set[str] = set()
        for paths in recorded:
            if paths is not None:
                claimed |= set(paths)
        if set(dupes[base]) - claimed:
            moves.append((base, sorted(claimed), sorted(dupes[base])))
    return moves
