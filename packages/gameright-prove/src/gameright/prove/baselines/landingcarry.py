from __future__ import annotations
from .component import RAISES_KEY, _raises_of
from .baselinelines import _canon
from .baselineform import _entry_key, _recorded_size
from .baselinecap import _recorded_paths


def _landing_carry(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    kind: str,
    name: str,
) -> tuple[dict, list]:
    """(extras, raises) one entry carries into a landing
    derivation: the extra keys the versions' records for it
    carry (the judged keys and the raises list excluded),
    and every version's raise records for it.

    The fullest claim's record is the operative one — the
    record standing at the greatest judged value (a size
    entry's recorded bytes, a dupe's recorded path count, a
    component's recorded total; ties break toward ours, the
    branch being landed, over theirs, over the base) — so
    its value wins where two records set the same key; a key
    standing on only one side's record is kept regardless.
    Raise records ride in base / ours / theirs order, deduped
    by their canonical form: every landing's record
    survives, once."""
    indexed: list[tuple[int, int, dict]] = []
    for order, (sizes, dupe_records, comp_records) in enumerate(claims):
        source = (
            sizes
            if kind == "path"
            else dupe_records
            if kind == "dupe"
            else comp_records
        )
        record = source.get(name)
        if record is None:
            continue
        if kind == "dupe":
            paths = _recorded_paths(record)
            weight = len(paths) if paths is not None else -1
        else:
            judged = _recorded_size(record)
            weight = judged if judged is not None else -1
        preference = (0, 2, 1)[order]
        indexed.append((weight, preference, record))
    if not indexed:
        return {}, []
    judged_keys = (
        {"path", "bytes"}
        if kind == "path"
        else {"dupe", "paths"}
        if kind == "dupe"
        else {"component", "bytes"}
    )
    primary = max(indexed, key=lambda item: (item[0], item[1]))[2]
    extras: dict = {}
    for _weight, _preference, record in indexed:
        for key, value in record.items():
            if key not in judged_keys and key != RAISES_KEY:
                extras.setdefault(key, value)
    for key, value in primary.items():
        if key not in judged_keys and key != RAISES_KEY:
            extras[key] = value
    raises: list = []
    seen: set[str] = set()
    for sizes, dupe_records, comp_records in claims:
        source = (
            sizes
            if kind == "path"
            else dupe_records
            if kind == "dupe"
            else comp_records
        )
        record = source.get(name)
        if record is None:
            continue
        for raise_record in _raises_of(record):
            canon = _canon(raise_record)
            if canon not in seen:
                seen.add(canon)
                raises.append(raise_record)
    return extras, raises


def _claims_from_payload(
    payload: list,
) -> list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]]:
    """The claims a landed payload itself makes, in the
    landing derivation's claims shape: the payload's records
    standing as all three versions. Deriving against these
    claims is deriving the landed baseline again — the
    idempotence verification's second pass."""
    sizes: dict[str, dict] = {}
    dupes: dict[str, dict] = {}
    components: dict[str, dict] = {}
    for record in payload:
        key = _entry_key(record)
        if key is None:
            continue
        kind, name = key
        target = (
            sizes if kind == "path" else dupes if kind == "dupe" else components
        )
        target[name] = record
    triple = (sizes, dupes, components)
    return [triple, triple, triple]


def _landing_idempotence_defect(
    rel: str, payload: list, second: list
) -> list[str]:
    """The defect lines when a landing derivation's payload
    is not a fixed point of its own derivation: the second
    payload — derived against the first standing as its
    claims — beside the first, every entry the second
    derivation would change named. An empty list means the
    derivation is idempotent: deriving the landed baseline
    again changes nothing."""

    def by_key(rows: list) -> dict:
        keyed = {}
        for record in rows:
            key = _entry_key(record)
            if key is not None:
                keyed[key] = _canon(record)
        return keyed

    first, again = by_key(payload), by_key(second)
    changed = sorted(
        key[1]
        for key in set(first) | set(again)
        if first.get(key) != again.get(key)
    )
    if not changed:
        return []
    return [
        f"{rel}: the landing derivation is not idempotent — "
        "deriving the landed baseline again would change "
        f"{len(changed)} "
        f"{'entry' if len(changed) == 1 else 'entries'} "
        f"({', '.join(changed)}), so the landed baseline "
        "would not stand as derived. Nothing was written. "
        "A derived baseline must be a fixed point of its "
        "derivation; this is a defect in the derivation, "
        "not in the tree."
    ]


def _greatest_claim_records(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
) -> dict[str, dict]:
    """{path: record} — for each size entry any version
    claimed, the record standing at the greatest judged
    size any version recorded for it: the prior shape
    _tracked_sizes judges a landing derivation's tracked
    universe against (issue #924). A record whose size
    cannot be read stands as the path's record only when
    no readable one does — an unreadable claim is not
    judged, as in _landing_size_moves."""
    greatest: dict[str, dict] = {}
    for sizes, _dupes, _comps in claims:
        for path, record in sizes.items():
            standing = greatest.get(path)
            if standing is None:
                greatest[path] = record
                continue
            now = _recorded_size(record)
            held = _recorded_size(standing)
            if now is not None and (held is None or now > held):
                greatest[path] = record
    return greatest
