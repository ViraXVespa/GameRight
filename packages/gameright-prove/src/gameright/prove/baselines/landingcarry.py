from __future__ import annotations
from collections import Counter
from .component import RAISES_KEY, _raises_of
from .baselinelines import _canon
from .baselineform import _entry_key, _recorded_size
from .baselinecap import _recorded_paths


def _version_records(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    kind: str,
    name: str,
) -> list[dict | None]:
    """The entry's record at each version, in the claims'
    own order — merge base, ours (the branch being
    landed), theirs (the incoming ref, current main)."""
    records: list[dict | None] = []
    for sizes, dupe_records, comp_records in claims:
        source = (
            sizes
            if kind == "path"
            else dupe_records
            if kind == "dupe"
            else comp_records
        )
        records.append(source.get(name))
    return records


def _added_raises(base_raises: list, side_raises: list) -> list:
    """The records a side's list adds beyond the base's,
    in the side's own order — the base's records matched
    by canonical form, counted, as the base check matches
    them: a record both sides carry is the base's, and a
    record a side carries twice over the base stands
    once in its added list."""
    remaining = Counter(_canon(record) for record in base_raises)
    added: list = []
    for record in side_raises:
        canon = _canon(record)
        if remaining[canon] > 0:
            remaining[canon] -= 1
        else:
            added.append(record)
    return added


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _chain_problem(rel: str, kind: str, name: str, why: str) -> str:
    return (
        f"{rel}: the landing derivation cannot state the "
        f"raise chain for {kind} {name}: {why} Nothing was "
        "written. A chain the derivation cannot compose is "
        "refused, never banked in an interleaved form."
    )


def _compose_path_chain(
    rel: str,
    kind: str,
    name: str,
    base_raises: list,
    base_end: int | None,
    sides: list[tuple[dict | None, list]],
) -> tuple[list, str]:
    """(raises, problem) — a size entry's chain composed
    as a walk (issue #2100): the base's records whole,
    then each side's added records in the order the
    sides stand — the incoming side (current main)
    first, the landing side after — each record standing
    as recorded where the chain has not already covered
    its move, and re-saved against the merged state
    where it has: a record whose move the standing chain
    already covers does not stand again; a record
    crossing the chain's end is restated from that end,
    carrying its own reason and issue, so the composed
    chain walks contiguously from the base's standing
    bytes to the derived value. A record that starts
    past the chain's end would leave a span no record
    covers, and a side whose records do not reach the
    value its own baseline records states a chain the
    derivation cannot compose — both refuse in plain
    words, and the interleaved form is never banked.
    """
    chain = list(base_raises)
    running = base_end
    for record_side, added in sides:
        if not added:
            continue
        side_end = (
            _recorded_size(record_side) if record_side else None
        )
        if side_end is None:
            return [], _chain_problem(
                rel, kind, name,
                "a version's recorded size cannot be read.",
            )
        for record in added:
            if not isinstance(record, dict) or not _is_int(
                record.get("to")
            ):
                return [], _chain_problem(
                    rel, kind, name,
                    "a raise record cannot be read as a move.",
                )
            frm, to = record.get("from"), record.get("to")
            if running is not None and to <= running:
                continue
            if frm is None:
                if running is not None:
                    restated = dict(record)
                    restated["from"] = running
                    chain.append(restated)
                    running = to
                    continue
                chain.append(record)
                running = to
                continue
            if not _is_int(frm):
                return [], _chain_problem(
                    rel, kind, name,
                    "a raise record cannot be read as a move.",
                )
            if frm > running:
                return [], _chain_problem(
                    rel, kind, name,
                    "a side's raise records start at "
                    f"{frm}, past the standing chain's end "
                    f"at {running} — the span between them "
                    "is one no record covers.",
                )
            if frm < running:
                restated = dict(record)
                restated["from"] = running
                chain.append(restated)
            else:
                chain.append(record)
            running = to
        if running is not None and running < side_end:
            return [], _chain_problem(
                rel, kind, name,
                "a side's raise records end at "
                f"{running}, not at the value its own "
                f"baseline records ({side_end}).",
            )
    return chain, ""


def _compose_raises(
    rel: str,
    kind: str,
    name: str,
    versions: list[dict | None],
) -> tuple[list, str]:
    """(raises, problem) — one entry's raise chain as the
    landing derivation composes it (issue #2100).

    A size entry's chain is composed as a walk under the
    current pair (see _compose_path_chain): the merge
    base's chain whole, current main's added records,
    then the landing change's re-saved raises — the form
    the coverage read judges. The component and dupe
    kinds carry no byte walk: their records stand as the
    union of the versions', every claim of every side
    standing once (issue #1286's form for components;
    a dupe's records carry path sets, judged by their
    own reads).
    """
    base_record, ours_record, theirs_record = versions
    base_raises = _raises_of(base_record) if base_record else []
    ours_raises = _raises_of(ours_record) if ours_record else []
    theirs_raises = _raises_of(theirs_record) if theirs_record else []
    ours_added = _added_raises(base_raises, ours_raises)
    theirs_added = _added_raises(base_raises, theirs_raises)
    if kind == "path" and (ours_added or theirs_added):
        base_end = (
            _recorded_size(base_record) if base_record else None
        )
        return _compose_path_chain(
            rel, kind, name, base_raises, base_end,
            [(theirs_record, theirs_added), (ours_record, ours_added)],
        )
    raises: list = []
    seen: set[str] = set()
    for record in [*base_raises, *ours_added, *theirs_added]:
        canon = _canon(record)
        if canon not in seen:
            seen.add(canon)
            raises.append(record)
    return raises, ""


def _landing_carry(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    kind: str,
    name: str,
    rel: str = "",
) -> tuple[dict, list, str]:
    """(extras, raises, problem) one entry carries into a
    landing derivation: the extra keys the versions'
    records for it carry (the judged keys and the raises
    list excluded), its raise chain composed under the
    current pair (see _compose_raises), and the problem
    when that chain cannot be stated.

    The fullest claim's record is the operative one — the
    record standing at the greatest judged value (a size
    entry's recorded bytes, a dupe's recorded path count, a
    component's recorded total; ties break toward ours, the
    branch being landed, over theirs, over the base) — so
    its value wins where two records set the same key; a key
    standing on only one side's record is kept regardless.
    """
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
        return {}, [], ""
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
    raises, problem = _compose_raises(
        rel, kind, name, _version_records(claims, kind, name)
    )
    return extras, raises, problem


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
