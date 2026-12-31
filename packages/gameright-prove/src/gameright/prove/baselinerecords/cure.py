from __future__ import annotations
import json
from pathlib import Path
from .fold import _entry_key_of, _parse_record_texts, _record_problem
from .record import _record_files_in, is_claim, record_digest, record_filename, records_dir_rel
from .entry import _resolved_entry


def _cure_forks_db(root: Path, rel: str, conn, repo: str):
    """The fork cure over rows: the file form's composition
    (see cure_forks) with the landed context's records for
    the record files and row inserts for the writes, under
    the same refusals in the same words."""
    from ..basedb import store as _store

    records = _store.landed_records(conn, repo, rel)
    if not records:
        return [], ""
    for filename, record in records:
        problem = _record_problem(record, f"{rel}: {filename}")
        if problem:
            return [], problem
    by_key: dict[tuple[str, str], dict[str, tuple[str, dict]]] = {}
    for filename, record in records:
        digest = record_digest(record)
        by_key.setdefault(_entry_key_of(record["key"]), {})[digest] = (
            filename,
            record,
        )
    written: list[str] = []
    for (kind, name), chain in sorted(by_key.items()):
        named = {
            digest: record.get("after") or []
            for digest, (_, record) in chain.items()
        }
        chained_into = {parent for afters in named.values() for parent in afters}
        sinks = sorted(digest for digest in chain if digest not in chained_into)
        label = f"{kind} {name}"
        if not sinks:
            return written, (
                f"{rel}: the records for {label} form a "
                "cycle — every record succeeds another, so no "
                "standing head stands for a resolution to "
                "succeed. The cycle is a person's to break, "
                "by hand; the derivation does not compose "
                "over it."
            )
        seen: set[str] = set()
        stack = list(sinks)
        while stack:
            digest = stack.pop()
            if digest in seen:
                continue
            seen.add(digest)
            stack.extend(named.get(digest, []))
        stray = sorted(digest for digest in chain if digest not in seen)
        if len(sinks) == 1 and not stray:
            continue
        heads = sorted(sinks + stray)
        entries = [chain[digest][1].get("entry") for digest in heads]
        standing = [entry for entry in entries if entry is not None]
        if standing and kind != "dupe" and any(
            not isinstance(entry.get("bytes"), int) for entry in standing
        ):
            return written, (
                f"{rel}: the records for {label} cannot be "
                "resolved by recording: a standing head "
                "carries no recorded size for the entry, so "
                "the union of the heads' claims cannot be "
                "stated. The head's own record is a person's "
                "to settle; nothing was written for this "
                "entry."
            )
        if standing and len(standing) != len(entries):
            return written, (
                f"{rel}: the records for {label} cannot be "
                "resolved by recording: one standing head "
                "discharges the entry while another carries "
                "it standing, so no union of their claims "
                "can be stated. A discharge against a "
                "standing form is a genuine conflict — a "
                "person's decision, recorded by hand; "
                "nothing was written for this entry."
            )
        if not standing:
            record = {
                "baseline": rel,
                "kind": "remove",
                "key": {kind: name},
                "after": heads,
                "entry": None,
            }
        else:
            ordered = [
                chain[digest][1].get("entry") for digest in heads
            ]
            record = {
                "baseline": rel,
                "kind": "resolve",
                "key": {kind: name},
                "after": heads,
                "entry": _resolved_entry((kind, name), ordered),
            }
        if _store.insert_record(conn, repo, rel, record, "landed"):
            written.append(record_filename(record))
    conn.commit()
    return written, ""


def cure_forks(root: Path, rel: str) -> tuple[list[str], str]:
    """(written, problem) — the derivation's own fork cure
    (issue #1874): for every entry whose standing records
    fork — two or more standing heads, or a chain standing
    detached from the head — compose and write the resolve
    record the fold's own words prescribe, chaining from
    every head and carrying the union of their claims (see
    _resolved_entry), so the fold stands whole again with
    no side taken whole and no seat's hand. An entry every
    head discharges is resolved by a remove record chaining
    every head: the entry stands discharged, both
    discharges recorded as succeeded.

    A chain whose union cannot be stated is a problem in
    plain words and no record is written for that entry:
    a discharge standing against a standing form (one head
    removes the entry, another carries it) is a genuine
    conflict — a person's decision, not a composition —
    and a chain with no standing head at all (a cycle) has
    nothing for a resolution to succeed. A record that
    cannot be read, or fails the records' grammar, is the
    fold's own problem, returned as it stands: a malformed
    record is not a fork, and this cure does not touch it.
    Entries already whole record nothing."""
    from ..basedb import store as _store

    conn, repo, _context, problem = _store.write_session(root, rel)
    if problem:
        return [], problem
    if conn is not None:
        try:
            return _cure_forks_db(root, rel, conn, repo)
        finally:
            conn.close()
    files = _record_files_in(root, rel)
    if not files:
        return [], ""
    texts: list[tuple[str, str]] = []
    for path in files:
        try:
            texts.append((path.name, path.read_text(encoding="utf-8-sig")))
        except OSError as exc:
            return [], f"{rel}: the record {path.name} could not be read: {exc}"
    records, problem = _parse_record_texts(texts, source=rel)
    if problem:
        return [], problem
    assert records is not None
    for filename, record in records:
        problem = _record_problem(record, f"{rel}: {filename}")
        if problem:
            return [], problem
    by_key: dict[tuple[str, str], dict[str, tuple[str, dict]]] = {}
    for filename, record in records:
        if is_claim(record):
            # A claim is not a link and never the cure's
            # business: it chains at the landing, and a
            # fork among the chained records is cured
            # exactly as if the claim did not stand.
            continue
        digest = record_digest(record)
        by_key.setdefault(_entry_key_of(record["key"]), {})[digest] = (
            filename,
            record,
        )
    folder = root / records_dir_rel(rel, root)
    written: list[str] = []
    for (kind, name), chain in sorted(by_key.items()):
        named = {
            digest: record.get("after") or []
            for digest, (_, record) in chain.items()
        }
        chained_into = {parent for afters in named.values() for parent in afters}
        sinks = sorted(digest for digest in chain if digest not in chained_into)
        label = f"{kind} {name}"
        if not sinks:
            return written, (
                f"{rel}: the records for {label} form a "
                "cycle — every record succeeds another, so no "
                "standing head stands for a resolution to "
                "succeed. The cycle is a person's to break, "
                "by hand; the derivation does not compose "
                "over it."
            )
        seen: set[str] = set()
        stack = list(sinks)
        while stack:
            digest = stack.pop()
            if digest in seen:
                continue
            seen.add(digest)
            stack.extend(named.get(digest, []))
        stray = sorted(digest for digest in chain if digest not in seen)
        if len(sinks) == 1 and not stray:
            continue
        heads = sorted(sinks + stray)
        entries = [chain[digest][1].get("entry") for digest in heads]
        standing = [entry for entry in entries if entry is not None]
        if standing and kind != "dupe" and any(
            not isinstance(entry.get("bytes"), int) for entry in standing
        ):
            return written, (
                f"{rel}: the records for {label} cannot be "
                "resolved by recording: a standing head "
                "carries no recorded size for the entry, so "
                "the union of the heads' claims cannot be "
                "stated. The head's own record is a person's "
                "to settle; nothing was written for this "
                "entry."
            )
        if standing and len(standing) != len(entries):
            return written, (
                f"{rel}: the records for {label} cannot be "
                "resolved by recording: one standing head "
                "discharges the entry while another carries "
                "it standing, so no union of their claims "
                "can be stated. A discharge against a "
                "standing form is a genuine conflict — a "
                "person's decision, recorded by hand; "
                "nothing was written for this entry."
            )
        if not standing:
            record = {
                "baseline": rel,
                "kind": "remove",
                "key": {kind: name},
                "after": heads,
                "entry": None,
            }
        else:
            ordered = [
                chain[digest][1].get("entry") for digest in heads
            ]
            record = {
                "baseline": rel,
                "kind": "resolve",
                "key": {kind: name},
                "after": heads,
                "entry": _resolved_entry((kind, name), ordered),
            }
        filename = record_filename(record)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / filename
        if not target.is_file():
            target.write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n"
            )
            written.append(f"{records_dir_rel(rel, root)}/{filename}")
    return written, ""
