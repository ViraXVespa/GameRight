from __future__ import annotations
import json
from pathlib import Path
from .fold import _entry_key_of, _parse_record_texts, _record_problem, fold_records
from .record import _record_files_in, _record_texts_at_ref, is_claim, record_digest


def _db_records(root: Path, rel: str):
    """([(filename, record)], problem) from the baselines
    database, or None when the tree's records do not stand
    there — the repo stands in no schema, or the database
    cannot be reached (a read falls back to the tree's own
    standing form: its record files, or its render). The
    records are the landed chains with the claims of the
    landed set and of the tree's own context."""
    from ..basedb import store as _store

    repo = _store.crossed_repo(root)
    if repo is None:
        return None
    conn = _store.connect()
    if conn is None:
        return None
    try:
        context = _store.tree_context(root)
        contexts = ["landed"] + ([context] if context else [])
        records = _store.load_records(conn, repo, rel, contexts)
    finally:
        conn.close()
    if not records and _record_files_in(root, rel):
        # No rows stand for the baseline while record files
        # stand in the tree: the tree is pre-crossing, and
        # its files are the record. The database form begins
        # where the crossing loads the population and the
        # files retire.
        return None
    for filename, record in records:
        problem = _record_problem(record, f"{rel}: {filename}")
        if problem:
            return [], problem
    return records, ""


def claims_standing(
    root: Path, rel: str
) -> tuple[list[tuple[str, dict]], str]:
    """([(filename, claim)], problem) — the claims standing
    in the tree for the baseline at rel: the bank's
    decisions carried unchained (issue #2027), each
    grammar-checked in the records' own grammar. No
    records standing is no claims, not a problem. A
    record that fails the grammar is the fold's problem,
    returned in its words — a malformed record is not a
    claim, and no read prices claims over one."""
    db = _db_records(root, rel)
    if db is not None:
        records, problem = db
        if problem:
            return [], problem
        return [
            (filename, record)
            for filename, record in records
            if is_claim(record)
        ], ""
    files = _record_files_in(root, rel)
    if not files:
        return [], ""
    texts: list[tuple[str, str]] = []
    for path in files:
        try:
            texts.append((path.name, path.read_text(encoding="utf-8-sig")))
        except OSError as exc:
            return [], (
                f"{rel}: the record {path.name} could not be "
                f"read: {exc}"
            )
    records, problem = _parse_record_texts(texts, source=rel)
    if problem:
        return [], problem
    assert records is not None
    claims: list[tuple[str, dict]] = []
    for filename, record in records:
        problem = _record_problem(record, f"{rel}: {filename}")
        if problem:
            return [], problem
        if is_claim(record):
            claims.append((filename, record))
    return claims, ""


def fold_baseline(
    root: Path, rel: str
) -> tuple[list | None, dict, str]:
    """(payload, heads, problem) — the fold of the records
    standing in the tree for the baseline at rel. A None
    payload with an empty problem means no records stand:
    the baseline stands in its file form, and the fold has
    nothing to say."""
    db = _db_records(root, rel)
    if db is not None:
        records, problem = db
        if problem:
            return None, {}, problem
        if not records:
            return None, {}, ""
        return fold_records(records, source=rel)
    files = _record_files_in(root, rel)
    if not files:
        return None, {}, ""
    texts: list[tuple[str, str]] = []
    for path in files:
        try:
            texts.append((path.name, path.read_text(encoding="utf-8-sig")))
        except OSError as exc:
            return None, {}, (
                f"{rel}: the record {path.name} could not be "
                f"read: {exc}"
            )
    records, problem = _parse_record_texts(texts, source=rel)
    if problem:
        return None, {}, problem
    assert records is not None
    return fold_records(records, source=rel)


def fold_baseline_at_ref(
    root: Path, rel: str, ref: str
) -> tuple[list | None, str]:
    """(payload, problem) — the fold of the records
    standing for the baseline at a git ref. A None payload
    with an empty problem means no records stand at the
    ref: the ref's baseline stands in its file form."""
    texts, problem = _record_texts_at_ref(root, rel, ref)
    if problem:
        return None, problem
    if texts is None:
        return None, ""
    records, parse_problem = _parse_record_texts(texts, source=rel)
    if parse_problem:
        return None, parse_problem
    assert records is not None
    payload, _heads, fold_problem = fold_records(records, source=rel)
    return payload, fold_problem


def fold_baseline_history(
    root: Path, rel: str
) -> tuple[dict | None, str]:
    """({(kind, name): {"raises": [...]}}, problem) — the
    raise history standing in the tree for each entry,
    gathered across every record that states it: the
    chain's records and the claims alike. The fold states
    an entry as one form — the chain's head with the
    greatest claim applied over it — but the entry's
    history stands across all its records: a banking
    landing's claims stand on the base unchained until a
    landing act chains them, and their raises are the
    base's standing history exactly as the chain's are.
    The claim judgement reads this beside the folded
    forms (issue #2840): a record absent from a claim's
    snapshot but standing anywhere in the tree's records
    for the entry was banked after the claim was written
    — the base's own movement — not removed by the
    change; the fold's substitution of one form for the
    entry is not a removal. A None map with an empty
    problem means no records stand: the baseline stands
    in its file form, where the file is the entry's only
    statement and this read has nothing to add."""
    db = _db_records(root, rel)
    if db is not None:
        records, problem = db
        if problem:
            return None, problem
        if not records:
            return None, ""
        return _history_of(records, rel)
    files = _record_files_in(root, rel)
    if not files:
        return None, ""
    texts: list[tuple[str, str]] = []
    for path in files:
        try:
            texts.append((path.name, path.read_text(encoding="utf-8-sig")))
        except OSError as exc:
            return None, (
                f"{rel}: the record {path.name} could not be "
                f"read: {exc}"
            )
    records, problem = _parse_record_texts(texts, source=rel)
    if problem:
        return None, problem
    assert records is not None
    return _history_of(records, rel)


def _history_of(records, rel: str):
    """({(kind, name): {"raises": [...]}}, problem) — the
    raise history across a record set, the fold_baseline_
    history read over whichever store carried the records."""
    history: dict[tuple[str, str], dict] = {}
    for filename, record in records:
        problem = _record_problem(record, f"{rel}: {filename}")
        if problem:
            return None, problem
        entry = record.get("entry")
        if not isinstance(entry, dict):
            continue
        raises = entry.get("raises")
        if not isinstance(raises, list) or not raises:
            continue
        slot = history.setdefault(
            _entry_key_of(record["key"]), {"raises": []}
        )
        slot["raises"].extend(raises)
    return history, ""


def payload_text(payload: list) -> str:
    """The canonical text of a folded baseline: the whole
    payload rendered expanded, the writers' historical
    output when no standing form stands to preserve."""
    if not payload:
        return "[]\n"
    return json.dumps(payload, indent=2) + "\n"


def materialize(root: Path, rel: str) -> str:
    """Write the baseline file at rel as the fold of its
    records — the materialization every reader that needs
    a file standing receives. Returns a problem in plain
    words, or "" when the file stands folded. No records
    standing is a problem: there is nothing to materialize,
    and the file form is not this function's to invent."""
    payload, _heads, problem = fold_baseline(root, rel)
    if problem:
        return problem
    if payload is None:
        return (
            f"{rel}: no decision records stand for this "
            "baseline, so there is no fold to materialize"
        )
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(payload_text(payload), encoding="utf-8", newline="\n")
    return ""


def _decision_kind(old: dict | None, new: dict | None) -> str:
    """The kind a payload move records: a new entry banks,
    a vanished one is removed, a growth whose raises list
    grew is a raise, a fall is a shrink, anything else a
    restate of the standing form."""
    if old is None:
        return "bank"
    if new is None:
        return "remove"
    old_raises = old.get("raises") if isinstance(old.get("raises"), list) else []
    new_raises = new.get("raises") if isinstance(new.get("raises"), list) else []
    if len(new_raises) > len(old_raises):
        return "raise"
    old_bytes = old.get("bytes")
    new_bytes = new.get("bytes")
    if (
        isinstance(old_bytes, int)
        and isinstance(new_bytes, int)
        and new_bytes < old_bytes
    ):
        return "shrink"
    old_paths = old.get("paths")
    new_paths = new.get("paths")
    if (
        isinstance(old_paths, list)
        and isinstance(new_paths, list)
        and len(new_paths) < len(old_paths)
    ):
        return "shrink"
    if (
        isinstance(old_bytes, int)
        and isinstance(new_bytes, int)
        and new_bytes > old_bytes
    ) or (
        isinstance(old_paths, list)
        and isinstance(new_paths, list)
        and len(new_paths) > len(old_paths)
    ):
        return "raise"
    return "restate"


def _resolved_entry(
    key: tuple[str, str], entries: list[dict]
) -> dict:
    """The standing form a fork's resolution carries: the
    least form under which every head's claim still stands
    (issue #1874). The judged value is the greatest any
    head claims — a size entry's recorded bytes, a
    component's total, a dupe's path set grown to the union
    of every head's paths — the fullest claim's record is
    the operative one for the keys beyond the judged ones
    (the landing derivation's carry rule, _landing_carry in
    baselines.py, applied within one tree), and the raise
    records are every head's, in head-digest order, deduped
    by their canonical form: every claim of every side
    stands, once."""
    kind, name = key
    if kind == "dupe":
        judged: dict = {
            "paths": sorted(
                {path for entry in entries for path in entry.get("paths") or []}
            )
        }
        weight = lambda entry: len(entry.get("paths") or [])  # noqa: E731
    else:
        weight = lambda entry: (  # noqa: E731
            entry.get("bytes") if isinstance(entry.get("bytes"), int) else -1
        )
        judged = {}
    primary = max(entries, key=weight)
    if kind != "dupe":
        judged = {"bytes": primary.get("bytes")}
    resolved: dict = {kind: name}
    resolved.update(judged)
    extras: dict = {}
    for entry in entries:
        for field, value in entry.items():
            if field not in (kind, "bytes", "paths", "raises"):
                extras.setdefault(field, value)
    for field, value in primary.items():
        if field not in (kind, "bytes", "paths", "raises"):
            extras[field] = value
    resolved.update(extras)
    raises: list = []
    seen: set[str] = set()
    for entry in entries:
        for raise_record in entry.get("raises") or []:
            digest = record_digest(raise_record)
            if digest not in seen:
                seen.add(digest)
                raises.append(raise_record)
    if raises:
        resolved["raises"] = raises
    return resolved
