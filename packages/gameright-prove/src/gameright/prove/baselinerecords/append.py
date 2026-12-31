from __future__ import annotations
import json
from pathlib import Path
from .record import _KEY_NAMES, record_filename, records_dir_rel
from .entry import _decision_kind, claims_standing, fold_baseline
from .fold import _entry_key_of
from .cure import cure_forks


def _standing_fold(
    root: Path, rel: str
) -> tuple[list | None, dict, list[str], str]:
    """(payload, heads, cured, problem) — the baseline's
    standing fold, curing a forked chain first by the
    derivation's own act (issue #1874; see cure_forks):
    the resolve records are composed and written and the
    fold re-read, so a save over a merged tree whose two
    sides banked independently proceeds, and only a
    genuine conflict (cure_forks' own words) refuses it.
    The cure is the one chaining an in-branch act still
    performs: it repairs a chain earlier forms forked,
    deterministically — the same fork composes the same
    resolve record on every branch that meets it, so the
    copies merge as one file. A save's own decisions are
    never chained by it; they are claims (append_claims)
    until the landing chains them."""
    cured: list[str] = []
    payload, heads, problem = fold_baseline(root, rel)
    if problem:
        cured, cure_problem = cure_forks(root, rel)
        if cure_problem:
            return None, {}, cured, cure_problem
        payload, heads, problem = fold_baseline(root, rel)
        if problem:
            return None, {}, cured, problem
    return payload, heads, cured, ""


def _payload_moves(
    old_payload: list | None, new_payload: list
) -> list[tuple[tuple[str, str], str, dict | None]]:
    """[(key, kind, entry)] — the decisions that carry
    old_payload to new_payload: one per changed entry,
    in key order, the kind _decision_kind names and the
    entry the decision leaves standing (None discharges
    the entry). Entries the payload leaves unchanged
    decide nothing."""
    def by_key(payload: list | None) -> dict[tuple[str, str], dict]:
        keyed: dict[tuple[str, str], dict] = {}
        for entry in payload or []:
            if isinstance(entry, dict):
                for key_name in _KEY_NAMES:
                    if isinstance(entry.get(key_name), str) and entry.get(
                        key_name
                    ):
                        keyed[(key_name, entry[key_name])] = entry
                        break
        return keyed

    old_by_key = by_key(old_payload)
    new_by_key = by_key(new_payload)
    moves = []
    for key in sorted(set(old_by_key) | set(new_by_key)):
        old = old_by_key.get(key)
        new = new_by_key.get(key)
        if old == new:
            continue
        moves.append((key, _decision_kind(old, new), new))
    return moves


def _write_record(root: Path, rel: str, record: dict) -> str | None:
    """Write one record (or claim) file under its own
    filename; the tree-relative path, or None when the
    file already stands — the same decision recorded
    twice is the same file, so a repeat writes nothing."""
    filename = record_filename(record)
    folder = root / records_dir_rel(rel, root)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / filename
    if target.is_file():
        return None
    target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    return f"{records_dir_rel(rel, root)}/{filename}"


def _store_session(root: Path, rel: str):
    """(mode, conn, repo, context, problem) — where an append
    writes for this tree. mode "db": the tree's repo stands
    crossed and the baselines database answers; the append
    writes rows under context (the tree's own for claims,
    'landed' for the landing store — the caller names it).
    mode "file": the repo stands in no schema; the append
    writes record files as it always has. mode "refuse": the
    repo stands crossed but the database cannot be reached,
    or no context stands for the tree — a write that fell
    back to files would fork the record the database
    carries, so the append refuses in plain words."""
    from ..basedb import store as _store

    conn, repo, context, problem = _store.write_session(root, rel)
    if problem:
        return "refuse", None, repo, None, problem
    if conn is None:
        return "file", None, None, None, ""
    return "db", conn, repo, context, ""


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

    This is the landing act's store (and the file form's
    derivation course): chaining is allocated at the
    serializing point, so the chained write happens
    where the merge happens — an in-branch save writes
    claims instead (append_claims)."""
    mode, conn, repo, _context, problem = _store_session(root, rel)
    if problem:
        return [], problem
    try:
        old_payload, heads, cured, problem = _standing_fold(root, rel)
        if problem:
            return [], problem
        written: list[str] = []
        for key, kind, new in _payload_moves(old_payload, new_payload):
            record = {
                "baseline": rel,
                "kind": kind,
                "key": {key[0]: key[1]},
                "after": [heads[key]] if key in heads else [],
                "entry": new,
            }
            if mode == "db":
                from ..basedb import store as _store

                if _store.insert_record(conn, repo, rel, record, "landed"):
                    written.append(record_filename(record))
            else:
                path = _write_record(root, rel, record)
                if path is not None:
                    written.append(path)
        if mode == "db":
            conn.commit()
        return cured + written, ""
    finally:
        if conn is not None:
            conn.close()


def _claim_conflicts(
    root: Path,
    rel: str,
    moves: list[tuple[tuple[str, str], str, dict | None]],
) -> tuple[list[tuple[tuple[str, str], list[str]]], str]:
    """(blocked, problem) — the moves that cannot be
    claimed, each with the standing claims it stands
    against: a move carrying an entry standing (or
    discharging it) where a claim already standing for
    the same entry carries it in the opposite form. The
    fold refuses that pair wherever it is read and the
    chaining act refuses it in the same words — a
    discharge claim against a standing-form claim is
    the genuine conflict in claim form — so a save that
    wrote one would manufacture a baseline no read can
    judge and no landing can chain, and report success
    over a state that does not stand recorded (issue
    #2550). The refusal is the write's own, priced
    before anything is written."""
    claims, problem = claims_standing(root, rel)
    if problem:
        return [], problem
    by_key: dict[tuple[str, str], list[tuple[str, dict]]] = {}
    for filename, claim in claims:
        by_key.setdefault(_entry_key_of(claim["key"]), []).append(
            (filename, claim)
        )
    blocked: list[tuple[tuple[str, str], list[str]]] = []
    for key, _kind, new in moves:
        standing = by_key.get(key) or []
        if any(
            (claim.get("entry") is None) != (new is None)
            for _filename, claim in standing
        ):
            blocked.append(
                (key, sorted(filename for filename, _c in standing))
            )
    return blocked, ""


def _claim_conflict_problem(
    rel: str, blocked: list[tuple[tuple[str, str], list[str]]]
) -> str:
    """The save's refusal of the moves _claim_conflicts
    priced, in the fold's own vocabulary: each blocked
    entry named with the standing claims it stands
    against, and the route — the pair is a person's
    decision, recorded by hand, never a side the save
    takes by writing past it."""
    sentences = []
    for (kind, name), filenames in blocked:
        sentences.append(
            f"{rel}: the re-save cannot claim its move for "
            f"{kind} {name} — a standing claim "
            f"({', '.join(filenames)}) carries the entry in "
            "the opposite form, and a discharge claim "
            "against a standing-form claim is the genuine "
            "conflict in claim form: the fold refuses the "
            "pair wherever it is read and the landing act "
            "refuses it in the same words, so a save that "
            "wrote it would leave the baseline unjudged and "
            "unchainable. The pair stands for a person's "
            "decision, recorded by hand; no claim was "
            "written for this baseline"
        )
    return "; ".join(sentences) + "."


def append_claims(
    root: Path, rel: str, new_payload: list
) -> tuple[list[str], str]:
    """(written, problem) — record the moves from the
    baseline's standing fold to new_payload as claims:
    one claim file per changed entry, the decision
    (baseline, kind, key, entry) with no "after", chained
    by nobody in-branch (issue #2027's decoupling). The
    fold a claim is priced against already applies the
    claims standing over the chain, so a move an earlier
    claim of this same branch already carries records
    nothing — the claim standing is the branch's decision,
    and re-saving over it is idempotent. The claims chain
    at the landing (chain_claims, run by the landing
    store), serially, in landing order, so two branches
    claiming against the same head cannot fork what the
    merge joins: their claim files are different files,
    or the same file when the decision is the same.

    A move that stands against a standing claim in the
    fold's refused pairing (one discharges the entry,
    the other carries it standing) is not written: the
    save refuses it in plain words before writing
    anything (issue #2550; see _claim_conflicts)."""
    mode, conn, repo, context, problem = _store_session(root, rel)
    if problem:
        return [], problem
    try:
        old_payload, _heads, cured, problem = _standing_fold(root, rel)
        if problem:
            return [], problem
        moves = _payload_moves(old_payload, new_payload)
        blocked, conflict_problem = _claim_conflicts(root, rel, moves)
        if conflict_problem:
            return [], conflict_problem
        if blocked:
            return [], _claim_conflict_problem(rel, blocked)
        written: list[str] = []
        for key, kind, new in moves:
            claim = {
                "baseline": rel,
                "kind": kind,
                "key": {key[0]: key[1]},
                "entry": new,
            }
            if mode == "db":
                from ..basedb import store as _store

                if _store.insert_record(conn, repo, rel, claim, context):
                    written.append(record_filename(claim))
            else:
                path = _write_record(root, rel, claim)
                if path is not None:
                    written.append(path)
        if mode == "db":
            conn.commit()
        return cured + written, ""
    finally:
        if conn is not None:
            conn.close()
