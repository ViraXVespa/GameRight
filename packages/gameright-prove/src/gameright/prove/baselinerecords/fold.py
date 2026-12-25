from __future__ import annotations
import json
from .record import _KEY_NAMES, _RECORD_KINDS, record_digest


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
