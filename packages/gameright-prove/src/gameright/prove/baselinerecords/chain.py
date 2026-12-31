from __future__ import annotations
import json
from pathlib import Path
from .fold import _claim_weight, _entry_key_of, _parse_record_texts, _record_problem
from .record import (
    _record_files_in,
    is_claim,
    record_digest,
    record_filename,
    records_dir_rel,
)


def _chain_claims_db(root: Path, rel: str, conn, repo: str, context: str):
    """The chaining act over rows: the act's context claims
    chain into 'landed' serially per entry, each claim
    consumed as its chained record is written — the file
    form's act with rows for files, under the same
    refusals in the same words."""
    from ..basedb import store as _store

    # The act chains its own context's claims and the claims
    # of every branch the merge brought in (store.
    # merged_contexts) — the row form of the claim files
    # standing in the merged tree.
    contexts = [context] + [
        name for name in _store.merged_contexts(root) if name != context
    ]
    claims_pairs: list[tuple[str, str, dict]] = []
    for name in contexts:
        for filename, record in _store.claims_of(conn, repo, rel, name):
            claims_pairs.append((name, filename, record))
    if not claims_pairs:
        return [], ""
    for _ctx, filename, record in claims_pairs:
        problem = _record_problem(record, f"{rel}: {filename}")
        if problem:
            return [], problem
    claims: dict[tuple[str, str], list[tuple[str, str, dict]]] = {}
    for ctx, filename, record in claims_pairs:
        claims.setdefault(_entry_key_of(record["key"]), []).append(
            (ctx, filename, record)
        )
    for (kind, name), entry_claims in sorted(claims.items()):
        standing = [
            claim for _c, _f, claim in entry_claims if claim.get("entry") is not None
        ]
        if standing and len(standing) != len(entry_claims):
            return [], (
                f"{rel}: the claims for {kind} {name} cannot "
                "be chained — one discharges the entry while "
                "another carries it standing, so no chain "
                "can state both. A discharge against a "
                "standing form is a genuine conflict — a "
                "person's decision, recorded by hand; the "
                "landing chained nothing."
            )
    chained: dict[str, tuple[str, dict]] = {}
    for filename, record in _store.landed_records(conn, repo, rel):
        chained[record_digest(record)] = (filename, record)
    by_key: dict[tuple[str, str], dict[str, tuple[str, dict]]] = {}
    for digest, pair in chained.items():
        by_key.setdefault(_entry_key_of(pair[1]["key"]), {})[digest] = pair
    heads: dict[tuple[str, str], str | None] = {}
    for key, chain in by_key.items():
        named = {
            digest: record.get("after") or []
            for digest, (_f, record) in chain.items()
        }
        chained_into = {parent for afters in named.values() for parent in afters}
        sinks = [digest for digest in chain if digest not in chained_into]
        if len(sinks) != 1:
            continue
        seen: set[str] = set()
        stack = [sinks[0]]
        while stack:
            digest = stack.pop()
            if digest in seen:
                continue
            seen.add(digest)
            stack.extend(named.get(digest, []))
        if len(seen) == len(chain):
            heads[key] = sinks[0]
    written: list[str] = []
    for key in sorted(claims):
        if key in by_key and key not in heads:
            continue
        head = heads.get(key)
        ordered = sorted(
            claims[key],
            key=lambda claim: (
                _claim_weight(key, claim[2].get("entry")),
                record_digest(claim[2]),
            ),
        )
        for claim_context, _filename, claim in ordered:
            record = {
                "baseline": claim["baseline"],
                "kind": claim["kind"],
                "key": claim["key"],
                "after": [head] if head else [],
                "entry": claim.get("entry"),
            }
            _store.insert_record(conn, repo, rel, record, "landed")
            _store.delete_claim(conn, repo, record_digest(claim), claim_context)
            written.append(record_filename(record))
            head = record_digest(record)
    conn.commit()
    return written, ""


def chain_claims(root: Path, rel: str) -> tuple[list[str], str]:
    """(written, problem) — the landing act's chaining
    (issue #2027): every claim standing for the baseline
    becomes a record, chained from its entry's standing
    head, serially, in the order this act runs — the
    serializing point allocating the chain, so a fork
    cannot be written. Claims for one entry chain in
    judged-weight order (digest order breaking ties):
    each succeeds the head the one before it left, and
    the last one's entry stands as the chain's head
    entry until the landing derivation's own append
    restates it from the merged tree's measurements.
    The claim file is removed as its record is written:
    after the act, no claim stands for any entry whose
    chain stood whole.

    Two compositions refuse, in plain words, with
    nothing written for any entry: a discharge claim
    standing against a standing-form claim for one
    entry (the genuine conflict in claim form — the
    landing act's signal on main, never a silence), and
    a record that fails the records' grammar (a
    malformed record is not chained over). An entry
    whose standing chain itself forks — a chain earlier
    forms left, the landing derivation's cure's ground —
    keeps its claims standing, named by the fold's own
    refusal wherever the baseline is read, for the
    derivation's append to settle first; the next
    landing chains them over the cured chain."""
    from ..basedb import store as _store

    conn, repo, context, problem = _store.write_session(root, rel)
    if problem:
        return [], problem
    if conn is not None:
        try:
            return _chain_claims_db(root, rel, conn, repo, context)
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
    chained: dict[str, tuple[str, dict]] = {}
    claims: dict[tuple[str, str], list[tuple[str, dict]]] = {}
    for filename, record in records:
        problem = _record_problem(record, f"{rel}: {filename}")
        if problem:
            return [], problem
        if is_claim(record):
            claims.setdefault(_entry_key_of(record["key"]), []).append(
                (filename, record)
            )
        else:
            chained[record_digest(record)] = (filename, record)
    if not claims:
        return [], ""
    for (kind, name), entry_claims in sorted(claims.items()):
        standing = [
            claim for _f, claim in entry_claims if claim.get("entry") is not None
        ]
        if standing and len(standing) != len(entry_claims):
            return [], (
                f"{rel}: the claims for {kind} {name} cannot "
                "be chained — one discharges the entry while "
                "another carries it standing, so no chain "
                "can state both. A discharge against a "
                "standing form is a genuine conflict — a "
                "person's decision, recorded by hand; the "
                "landing chained nothing."
            )
    # The standing head per entry, over the chained
    # records alone: an entry whose chain forks or
    # detaches has no single head to chain from, and its
    # claims stand for the derivation's cure to settle.
    by_key: dict[tuple[str, str], dict[str, tuple[str, dict]]] = {}
    for digest, pair in chained.items():
        by_key.setdefault(_entry_key_of(pair[1]["key"]), {})[digest] = pair
    heads: dict[tuple[str, str], str | None] = {}
    for key, chain in by_key.items():
        named = {
            digest: record.get("after") or []
            for digest, (_f, record) in chain.items()
        }
        chained_into = {parent for afters in named.values() for parent in afters}
        sinks = [digest for digest in chain if digest not in chained_into]
        if len(sinks) != 1:
            continue
        seen: set[str] = set()
        stack = [sinks[0]]
        while stack:
            digest = stack.pop()
            if digest in seen:
                continue
            seen.add(digest)
            stack.extend(named.get(digest, []))
        if len(seen) == len(chain):
            heads[key] = sinks[0]
    folder = root / records_dir_rel(rel, root)
    written: list[str] = []
    for key in sorted(claims):
        if key in by_key and key not in heads:
            continue
        head = heads.get(key)
        ordered = sorted(
            claims[key],
            key=lambda claim: (
                _claim_weight(key, claim[1].get("entry")),
                record_digest(claim[1]),
            ),
        )
        for filename, claim in ordered:
            record = {
                "baseline": claim["baseline"],
                "kind": claim["kind"],
                "key": claim["key"],
                "after": [head] if head else [],
                "entry": claim.get("entry"),
            }
            name = record_filename(record)
            target = folder / name
            if not target.is_file():
                target.write_text(
                    json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n"
                )
                written.append(f"{records_dir_rel(rel, root)}/{name}")
            (folder / filename).unlink()
            head = record_digest(record)
    return written, ""
