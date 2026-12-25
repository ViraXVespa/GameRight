from __future__ import annotations
import json
from pathlib import Path
from .record import _KEY_NAMES, record_filename, records_dir_rel
from .entry import _decision_kind, fold_baseline
from .cure import cure_forks


def append_records(
    root: Path, rel: str, new_payload: list
) -> tuple[list[str], str]:
    """(written, problem) — record the moves from the
    baseline's standing fold to new_payload as new record
    files, one per changed entry, each chaining from the
    entry's standing head. Entries the payload leaves
    unchanged record nothing. The records are the write;
    the caller materializes the file from the new fold
    afterwards, so what stands on disk is always the fold
    of what stands in the records.

    A fold standing forked is cured first, by the
    derivation's own act (issue #1874; see cure_forks):
    the resolve records are composed and written, the
    fold re-read, and this append chains from the resolved
    heads — so a save over a merged tree whose two sides
    banked independently proceeds, and only a genuine
    conflict (cure_forks' own words) refuses it."""
    cured: list[str] = []
    old_payload, heads, problem = fold_baseline(root, rel)
    if problem:
        cured, cure_problem = cure_forks(root, rel)
        if cure_problem:
            return [], cure_problem
        old_payload, heads, problem = fold_baseline(root, rel)
        if problem:
            return [], problem
    old_by_key: dict[tuple[str, str], dict] = {}
    for entry in old_payload or []:
        if isinstance(entry, dict):
            for key_name in _KEY_NAMES:
                if isinstance(entry.get(key_name), str) and entry.get(key_name):
                    old_by_key[(key_name, entry[key_name])] = entry
                    break
    new_by_key: dict[tuple[str, str], dict] = {}
    for entry in new_payload:
        if isinstance(entry, dict):
            for key_name in _KEY_NAMES:
                if isinstance(entry.get(key_name), str) and entry.get(key_name):
                    new_by_key[(key_name, entry[key_name])] = entry
                    break
    folder = root / records_dir_rel(rel, root)
    written: list[str] = []
    for key in sorted(set(old_by_key) | set(new_by_key)):
        old = old_by_key.get(key)
        new = new_by_key.get(key)
        if old == new:
            continue
        kind = _decision_kind(old, new)
        record = {
            "baseline": rel,
            "kind": kind,
            "key": {key[0]: key[1]},
            "after": [heads[key]] if key in heads else [],
            "entry": new,
        }
        filename = record_filename(record)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / filename
        if not target.is_file():
            target.write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8"
            )
            written.append(f"{records_dir_rel(rel, root)}/{filename}")
    return cured + written, ""
