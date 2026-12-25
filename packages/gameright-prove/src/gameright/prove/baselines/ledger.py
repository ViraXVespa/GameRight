from __future__ import annotations
from collections import Counter
from pathlib import Path
from .cap import GROWTH_LEDGER, LEDGER_BASELINES
from .baselinelines import _canon, _size_raise_record_problem
from .records import _git_lines


def _ledger_record_problem(record) -> str:
    """Why a ledger record cannot stand, or "" — the pawl's
    record validation, with the move half judged by the
    raise record's own grammar (_size_raise_record_problem):
    the baseline is one of the size baselines this module
    owns, the path is named, from/to are the move, the
    reason is stated, the issue is named in the form
    #1234."""
    if not isinstance(record, dict):
        return "it is not a record object"
    if record.get("baseline") not in LEDGER_BASELINES:
        return (
            "its baseline is not one of "
            + ", ".join(LEDGER_BASELINES)
        )
    if not isinstance(record.get("path"), str) or not record.get("path"):
        return "it names no path"
    return _size_raise_record_problem(record)


def _describe_ledger_record(record: dict) -> str:
    return (
        f"{record.get('baseline')}: {record.get('path')} "
        f"{record.get('from')} -> {record.get('to')}"
    )


def _ledger_key(record: dict) -> tuple:
    """A ledger record's derived half — the move it names,
    the key coverage is judged by: two records naming the
    same move are the one record, whoever wrote them."""
    return (
        record.get("baseline"),
        record.get("path"),
        record.get("from"),
        record.get("to"),
    )


def _ledger_moves(
    base_maps: dict[str, dict[str, int] | None],
    head_maps: dict[str, dict[str, int] | None],
) -> dict[tuple[str, str], tuple[int | None, int]]:
    """{(baseline, path): (from, to)} — the upward moves
    between two states of the size baselines: every entry
    that rose, and every entry one side never recorded
    (from is None — a new entry is an upward move). Falls
    and vanishings are the ratchet paying debt down and
    are not moves."""
    moves: dict[tuple[str, str], tuple[int | None, int]] = {}
    for rel in LEDGER_BASELINES:
        before, after = base_maps.get(rel), head_maps.get(rel)
        for path, to in (after or {}).items():
            frm = (before or {}).get(path)
            if frm is None or to > frm:
                moves[(rel, path)] = (frm, to)
    return moves


def _ledger_problems(
    base_maps: dict[str, dict[str, int] | None],
    head_maps: dict[str, dict[str, int] | None],
    base_records: list[dict],
    head_records: list[dict],
    ref_desc: str,
) -> list[str]:
    """The pawl's verdict on one change, as problem lines
    (empty is a pass): the ledger's records against the
    baselines' upward moves between the two states. The
    properties are the pawl's — a rose entry without its
    record fails, a record without its move fails, the
    history is append-only — with the coverage rule in
    the form the base check gave it (issue #472): the
    records added for one entry chain byte-exact from
    the value at the base to the standing value, so a
    move banked in stages is covered by its stages."""
    problems: list[str] = []
    by_canon: dict[str, dict] = {}
    for record in base_records + head_records:
        by_canon.setdefault(_canon(record), record)
    base_count = Counter(_canon(r) for r in base_records)
    head_count = Counter(_canon(r) for r in head_records)
    for canon in (base_count - head_count).elements():
        problems.append(
            f"{GROWTH_LEDGER}: the record "
            f"({_describe_ledger_record(by_canon[canon])}) stood "
            f"at {ref_desc} and was edited or removed — the "
            "ledger is append-only; land a correction as a "
            "new record"
        )
    remaining = Counter(base_count)
    added: list[dict] = []
    for record in head_records:
        canon = _canon(record)
        if remaining[canon] > 0:
            remaining[canon] -= 1
        else:
            added.append(record)
    moves = _ledger_moves(base_maps, head_maps)
    wellformed: dict[tuple, list[dict]] = {}
    for record in added:
        why = _ledger_record_problem(record)
        if why:
            problems.append(
                f"{GROWTH_LEDGER}: a record added by this "
                f"change cannot stand: {why}"
            )
            continue
        key = (record["baseline"], record["path"])
        wellformed.setdefault(key, []).append(record)
    covered: set[tuple[str, str]] = set()
    for key, records in wellformed.items():
        if key not in moves:
            for record in records:
                problems.append(
                    f"{GROWTH_LEDGER}: the record "
                    f"({_describe_ledger_record(record)}) names "
                    "no upward move in this change — records "
                    "land with their move, never ahead of it"
                )
            continue
        frm, to = moves[key]
        expected = frm
        chains = True
        for record in records:
            if record.get("from") != expected:
                chains = False
                break
            expected = record.get("to")
        if chains and expected == to:
            covered.add(key)
    for (rel, path), (frm, to) in sorted(moves.items()):
        if (rel, path) in covered:
            continue
        frm_desc = "no entry" if frm is None else f"{frm} bytes"
        problems.append(
            f"{rel}: {path} rose from {frm_desc} to {to} "
            f"bytes since {ref_desc} with no record in "
            f"{GROWTH_LEDGER} covering the move — its "
            "record is assembled at landing from the raise "
            "record standing on the entry (re-save with "
            "--allow-raise \"<reason>\" --raise-issue "
            "#<issue>), or bring the file down instead"
        )
    return problems


def _ledger_ref_problem(root: Path, ref: str) -> str:
    """Why the ledger's base ref cannot be read, or "" —
    the base check's wording for the same condition: an
    unresolvable ref judges nothing, in plain words."""
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"]
    )
    if code == -1:
        return (
            f"{GROWTH_LEDGER}: the ledger base {ref!r} could "
            "not be read — git itself could not be run on "
            "this machine, so the standing ledger cannot be "
            "judged against it."
        )
    if code != 0:
        return (
            f"{GROWTH_LEDGER}: the ledger base {ref!r} could "
            "not be read — no commit by that name in this "
            "tree's git history, so the standing ledger "
            "cannot be judged against it. Pass a ref that "
            "resolves (a merge base, a branch, a commit)."
        )
    return ""
