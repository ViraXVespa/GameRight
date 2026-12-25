from __future__ import annotations
from pathlib import Path
from .cap import GROWTH_LEDGER
from .ledgerstanding import _append_ledger_records, _ledger_chain, _ledger_inputs, _standing_ledger_state
from .ledger import _ledger_key, _ledger_moves, _ledger_problems, _ledger_record_problem, _ledger_ref_problem


def assemble_ledger(
    root: Path, ref: str
) -> tuple[list[dict], list[str]]:
    """Assemble the growth ledger's records at landing
    (issue #760): (appended records, problems) — for
    every upward baseline move between the ref and the
    standing tree that no standing ledger record names,
    the record is assembled from the move the machinery
    verifies and the authored half standing on the
    landed entry, and appended to the ledger. Nothing
    is written when a problem stands: a move whose entry
    carries no covering record, an authored record that
    cannot stand as a ledger record, or a standing
    record the adjudication refuses (a record without
    its move, an edited history) each refuse the whole
    assembly in the pawl's words, and the caller flags
    it rather than pushing past it. A tree carrying no
    ledger assembles nothing and owes nothing."""
    if not (root / GROWTH_LEDGER).is_file():
        return [], []
    problem = _ledger_ref_problem(root, ref)
    if problem:
        return [], [problem]
    base_maps, base_records, problems = _ledger_inputs(root, ref)
    if problems:
        return [], problems
    head_maps, entry_records, head_records, problem = (
        _standing_ledger_state(root)
    )
    if problem:
        return [], [problem]
    if head_records is None:
        return [], []
    moves = _ledger_moves(base_maps, head_maps)
    covered = {_ledger_key(record) for record in head_records}
    appended: list[dict] = []
    for (rel, path), (frm, to) in sorted(moves.items()):
        if (rel, path, frm, to) in covered:
            continue
        entry = entry_records.get(rel, {}).get(path) or {}
        chain = _ledger_chain(entry, frm, to)
        if chain is None:
            frm_desc = "no entry" if frm is None else f"{frm} bytes"
            problems.append(
                f"{rel}: {path} rose from {frm_desc} to {to} "
                "bytes, and no raise record standing on "
                "the entry covers the move — a deliberate "
                "raise lands with its record on the entry "
                "(re-save with --allow-raise \"<reason>\" "
                "--raise-issue #<issue>); the ledger's "
                "half is derived at landing, never "
                "authored, so there is nothing to "
                "assemble its record from"
            )
            continue
        for record in chain:
            assembled = {
                "baseline": rel,
                "path": path,
                "from": record.get("from"),
                "to": record.get("to"),
                "reason": record.get("reason"),
                "issue": record.get("issue"),
            }
            why = _ledger_record_problem(assembled)
            if why:
                problems.append(
                    f"{GROWTH_LEDGER}: the raise record "
                    f"standing on {path} in {rel} "
                    f"({record.get('from')} -> "
                    f"{record.get('to')}) cannot stand as "
                    f"a ledger record: {why}"
                )
                break
            key = _ledger_key(assembled)
            if key in covered:
                continue
            appended.append(assembled)
            covered.add(key)
    if problems:
        return [], problems
    problems = _ledger_problems(
        base_maps, head_maps, base_records, head_records + appended, ref
    )
    if problems:
        return [], problems
    if appended:
        _append_ledger_records(root, appended)
    return appended, []
