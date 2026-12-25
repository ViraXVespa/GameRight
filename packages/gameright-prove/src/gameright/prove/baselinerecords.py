"""Baseline records — a size baseline as a journal and its
fold (issue #1747).

The baselines' append-only raise chains used to live inside
one JSON file per baseline, so every chain-append merged
through the same file: concurrent raises on the two sides
of a merge-up met in one text, and a bad whole-side
resolution dropped the other side's records and manufactured
the next round's failures (GR #1586's closing account is
the type case). The split this module carries is the
journal/projection move applied to files:

- **The records are the journal.** A baseline's decisions —
  an entry banked, raised, shrunk, restated, discharged —
  version as individual append-only record files under
  ``state/baseline-records/<baseline>/``, one file per
  decision, so a new record never collides with a standing
  one. A record names its entry (its ``path`` / ``dupe`` /
  ``component`` key), the digests of the record(s) it
  succeeds (``after`` — empty for an entry's first record),
  and the entry's whole standing form after the decision
  (``entry`` — null when the decision discharges the entry).
  A record's identity is the digest of its canonical form,
  and its filename carries that digest: the same decision
  made on two branches is the same file, and two different
  decisions are two files, so record files merge the way
  journal entries do — by standing side by side.

- **The baseline file is the projection.** The committed
  JSON is the fold of the records: per entry, the standing
  form of the one record every other record for that entry
  chains into. The fold is a pure function of the records —
  no clock, no counter, no seat's say-so — so any tree
  state materializes the same baseline from the same
  records, and the JSON stops being versioned at all: it
  is an unversioned instance, materialized wherever a
  reader stands (the checks fold the records directly;
  :func:`materialize` writes the file for readers that
  need one standing).

A fork is a state, not a merge conflict: two records for
one entry that neither chains into the other (two raises
recorded against the same standing head, the same-entry
form of the old collision) leave the entry with two
standing heads, and the fold refuses in plain words naming
both — the cure is a further record (kind ``resolve``)
whose ``after`` names both heads and whose entry form is
the resolved standing form, never a side taken whole in
silence. Since issue #1874 the derivation composes that
record itself, in its append act (:func:`cure_forks`):
the resolved form is the least form under which every
head's claim still stands — the greatest judged value,
every head's raise records carried — and only a union
that cannot be stated (a discharge standing against a
standing form; a cycle with no head) still refuses, in
the cure's own words. The fold itself never cures: a
read judges the records as they stand, and the cure is
a write, recorded like every other decision.

A tree declares the form by carrying the records: a
baseline whose records stand is judged, saved and read at
refs through the fold, and its JSON file is a materialized
copy the fold governs. A baseline with no records stands
in the file form it always has — the two forms never mix
for one baseline, and the records' standing is the whole
declaration.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

from gameright.core.doclayout import tree_rel

RECORDS_REL = "state/baseline-records"

_RECORD_KINDS = ("bank", "raise", "shrink", "restate", "remove", "resolve")
_KEY_NAMES = ("path", "dupe", "component")


def records_dir_rel(rel: str, root: Path | None = None) -> str:
    """The records directory a baseline's decisions stand
    in, tree-relative: the baseline's own filename without
    its suffix, under the records root."""
    name = Path(rel).name
    if name.endswith(".json"):
        name = name[: -len(".json")]
    placed = f"{RECORDS_REL}/{name}"
    if root is None:
        return placed
    return tree_rel(root, placed)


def _record_files_in(root: Path, rel: str) -> list[Path]:
    """The record files standing in the tree for a baseline,
    sorted by name so every read walks them in one order."""
    folder = root / records_dir_rel(rel, root)
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.json"))


def records_stand(root: Path, rel: str) -> bool:
    """Whether any decision records stand for the baseline
    at rel in this tree — the form's whole declaration."""
    return bool(_record_files_in(root, rel))


def _git_lines(root: Path, args: list[str]) -> tuple[int, str]:
    """(returncode, stdout) for one git read in root; (-1, "")
    when git itself cannot be run."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
        )
    except OSError:
        return -1, ""
    return result.returncode, result.stdout


def _record_texts_at_ref(
    root: Path, rel: str, ref: str
) -> tuple[list[tuple[str, str]] | None, str]:
    """([(record filename, text)], problem) for the records
    standing for a baseline at a git ref — None when no
    records stand there. A ref that does not resolve is a
    problem in plain words: an anchor that cannot be read
    must refuse, never guess.

    The texts are read in one batch (issue #1944): the
    folder's names come from one ls-tree, and the records
    themselves from a single `git cat-file --batch`
    session — the diff-semantics preload's shape — never
    a subprocess per record. A real tree's records number
    in the thousands, and the per-record form priced a
    derivation in tens of minutes of process spawns for
    the identical texts."""
    folder = records_dir_rel(rel, root)
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"]
    )
    if code == -1:
        return None, (
            f"{rel}: the records at {ref!r} could not be read "
            "— git itself could not be run on this machine, so "
            "the base's records cannot anchor the judgement."
        )
    if code != 0:
        return None, (
            f"{rel}: the records at {ref!r} could not be read "
            "— no commit by that name in this tree's git "
            "history. Pass a ref that resolves (the base "
            "branch, a merge base, a commit)."
        )
    code, listing = _git_lines(
        root, ["ls-tree", "-r", "--name-only", ref, "--", folder]
    )
    if code != 0 or not listing.strip():
        return None, ""
    names = [
        name
        for name in sorted(name.strip() for name in listing.splitlines())
        if name.endswith(".json")
    ]
    if not names:
        return [], ""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "cat-file", "--batch"],
            input="".join(f"{ref}:{name}\n" for name in names).encode(),
            capture_output=True,
        ).stdout
    except OSError:
        return None, (
            f"{rel}: the records at {ref!r} could not be read "
            "— git itself could not be run on this machine, so "
            "the base's records cannot anchor the judgement."
        )
    texts: list[tuple[str, str]] = []
    at = 0
    for name in names:
        problem = (
            f"{rel}: the record {name} stands at {ref} "
            "but could not be read from it, so the base's "
            "records cannot anchor the judgement."
        )
        try:
            nl = out.index(b"\n", at)
            header = out[at:nl].split()
            if header[-1:] == [b"missing"]:
                return None, problem
            size = int(header[2])
            text = out[nl + 1 : nl + 1 + size].decode("utf-8", "replace")
        except (ValueError, IndexError):
            return None, problem
        texts.append((Path(name).name, text))
        at = nl + 1 + size + 1
    return texts, ""


def records_stand_at_ref(root: Path, rel: str, ref: str) -> bool:
    """Whether decision records stand for the baseline at a
    git ref. An unreadable ref reads as no records — the
    callers that judge on the answer read the fold itself,
    whose read names an unreadable ref as the problem it
    is."""
    texts, problem = _record_texts_at_ref(root, rel, ref)
    return not problem and texts is not None


def record_digest(record: dict) -> str:
    """A record's identity: the sha256 of its canonical
    form. One decision carries one digest however it is
    formatted on disk, so identity never rides on a
    filename, a clock, or a counter."""
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _slug(key: dict) -> str:
    """A filename-safe form of an entry's key name, with a
    short hash of the whole key so two names that sanitise
    alike still name different files."""
    name = next((key[k] for k in _KEY_NAMES if k in key), "entry")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-")[:40].strip("-")
    hashed = hashlib.sha256(
        json.dumps(key, sort_keys=True).encode("utf-8")
    ).hexdigest()[:8]
    return f"{slug or 'entry'}--{hashed}"


def record_filename(record: dict) -> str:
    """The filename a record stands under: its entry's slug
    and its own digest. The same decision recorded twice —
    on two branches, say — is the same file, so the two
    copies merge as one; a different decision is a
    different file, so decisions never collide."""
    return f"{_slug(record.get('key') or {})}--{record_digest(record)[:16]}.json"


def _record_problem(record, source: str) -> str:
    """Why a parsed record cannot stand, or "" — the
    grammar every record is read in, judged in plain words
    wherever it was read from."""
    if not isinstance(record, dict):
        return f"{source}: a baseline record must be a JSON object"
    if record.get("kind") not in _RECORD_KINDS:
        return (
            f"{source}: a baseline record's \"kind\" must be one "
            f"of {', '.join(_RECORD_KINDS)}"
        )
    key = record.get("key")
    if (
        not isinstance(key, dict)
        or sum(1 for name in _KEY_NAMES if name in key) != 1
        or not isinstance(next(iter(key.values())), str)
        or not next(iter(key.values()))
    ):
        return (
            f"{source}: a baseline record's \"key\" must name "
            "exactly one of \"path\", \"dupe\" or \"component\""
        )
    after = record.get("after")
    if not isinstance(after, list) or any(
        not isinstance(item, str) for item in after
    ):
        return (
            f"{source}: a baseline record's \"after\" must be "
            "a list of the digests it succeeds"
        )
    entry = record.get("entry")
    if record.get("kind") == "remove":
        if entry is not None:
            return (
                f"{source}: a \"remove\" record carries no "
                "entry — the discharge is the whole record"
            )
    elif not isinstance(entry, dict):
        return (
            f"{source}: a baseline record's \"entry\" must be "
            "the entry's standing form after the decision "
            "(null only for a \"remove\")"
        )
    return ""


def _entry_key_of(key: dict) -> tuple[str, str]:
    """The (kind, name) a record's key names — the
    baselines' own keying (path / dupe / component)."""
    for name in _KEY_NAMES:
        if name in key:
            return name, key[name]
    return "", ""


def fold_records(
    records: list[tuple[str, dict]], *, source: str
) -> tuple[list | None, dict[tuple[str, str], str], str]:
    """(payload, heads, problem) — the fold of parsed
    records: per entry, the standing form of the one record
    every other record for that entry chains into, and that
    record's digest as the entry's head. The payload stands
    in the writers' own order (size records by path, dupe
    records by basename, component records by name), so the
    fold renders the file the writers would have written.

    A fork — an entry with two standing heads, or a chain
    that never joins the head — is a problem in plain
    words, never a side taken whole: the cure is a
    ``resolve`` record chaining from every head."""
    by_key: dict[tuple[str, str], dict[str, tuple[str, dict]]] = {}
    for filename, record in records:
        problem = _record_problem(record, f"{source}: {filename}")
        if problem:
            return None, {}, problem
        digest = record_digest(record)
        by_key.setdefault(_entry_key_of(record["key"]), {})[digest] = (
            filename,
            record,
        )
    payload_by_kind: dict[str, list[dict]] = {
        "path": [],
        "dupe": [],
        "component": [],
    }
    heads: dict[tuple[str, str], str] = {}
    for (kind, name), chain in sorted(by_key.items()):
        named = {digest: record.get("after") or [] for digest, (_, record) in chain.items()}
        chained_into = {
            parent for afters in named.values() for parent in afters
        }
        sinks = [digest for digest in chain if digest not in chained_into]
        label = f"{kind} {name}"
        if not sinks:
            return None, {}, (
                f"{source}: the records for {label} form a "
                "cycle — every record succeeds another, so no "
                "standing head stands. Break the cycle with a "
                "record that succeeds the chain's head."
            )
        if len(sinks) > 1:
            heads_named = ", ".join(
                sorted(chain[digest][0] for digest in sinks)
            )
            return None, {}, (
                f"{source}: the records for {label} fork — "
                f"{len(sinks)} standing heads ({heads_named}) "
                "and no record chaining them together. Land "
                "a \"resolve\" record whose \"after\" names "
                "every head's digest and whose entry is the "
                "resolved standing form; a fork is cured by "
                "recording the resolution, never by taking a "
                "side whole."
            )
        sink = sinks[0]
        seen: set[str] = set()
        stack = [sink]
        while stack:
            digest = stack.pop()
            if digest in seen:
                continue
            seen.add(digest)
            stack.extend(named.get(digest, []))
        stray = [digest for digest in chain if digest not in seen]
        if stray:
            stray_named = ", ".join(
                sorted(chain[digest][0] for digest in stray)
            )
            return None, {}, (
                f"{source}: the records for {label} carry a "
                f"chain that never joins the standing head "
                f"({stray_named}). Land a \"resolve\" record "
                "chaining it in, or the fold cannot state "
                "the entry's standing form."
            )
        heads[(kind, name)] = sink
        entry = chain[sink][1].get("entry")
        if entry is not None:
            payload_by_kind[kind].append(entry)
    payload: list = []
    for kind in ("path", "dupe", "component"):
        key_name = {"path": "path", "dupe": "dupe", "component": "component"}[
            kind
        ]
        payload += sorted(
            payload_by_kind[kind], key=lambda entry: entry.get(key_name, "")
        )
    return payload, heads, ""


def _parse_record_texts(
    texts: list[tuple[str, str]], *, source: str
) -> tuple[list[tuple[str, dict]] | None, str]:
    """Parse record texts into (filename, record) pairs,
    or a problem in plain words."""
    records: list[tuple[str, dict]] = []
    for filename, text in texts:
        try:
            record = json.loads(text)
        except ValueError as exc:
            return None, f"{source}: {filename} could not be read: {exc}"
        records.append((filename, record))
    return records, ""


def fold_baseline(
    root: Path, rel: str
) -> tuple[list | None, dict, str]:
    """(payload, heads, problem) — the fold of the records
    standing in the tree for the baseline at rel. A None
    payload with an empty problem means no records stand:
    the baseline stands in its file form, and the fold has
    nothing to say."""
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
    target.write_text(payload_text(payload), encoding="utf-8")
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
                json.dumps(record, indent=2) + "\n", encoding="utf-8"
            )
            written.append(f"{records_dir_rel(rel, root)}/{filename}")
    return written, ""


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
