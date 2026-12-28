from __future__ import annotations
import json
from pathlib import Path
from .. import baselinerecords
from .baseline import _FORM_GAP, _FORM_HEAD, _FORM_TAIL


def _entry_key(record) -> tuple[str, str] | None:
    """The (kind, name) a baseline record is keyed by — its
    "path" for a size record, its "dupe" for a dupe record,
    its "component" for a component record (issue #748) —
    the _prior_baseline_entries keying; None when the record
    names none and so stands outside the writers' payload
    entirely."""
    if isinstance(record, dict):
        name = record.get("path")
        if isinstance(name, str) and name:
            return "path", name
        name = record.get("dupe")
        if isinstance(name, str) and name:
            return "dupe", name
        name = record.get("component")
        if isinstance(name, str) and name:
            return "component", name
    return None


def _baseline_form(root: Path, rel: str):
    """The standing baseline's text form, or None when the
    text does not scan as a plain list of records (see the
    section header): (head, gap, tail, spans, single_line) —
    the text before the first entry, the separator standing
    between entries, the text after the last, a map from each
    entry's key to (its raw span, its record) with a later
    record standing over an earlier one as in the loaders,
    and whether the file's entries stand single-line."""
    path = root / rel
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return None
    decoder = json.JSONDecoder()
    size = len(text)
    index = 0
    while index < size and text[index].isspace():
        index += 1
    if index >= size or text[index] != "[":
        return None
    index += 1
    entries: list[tuple[int, int, dict]] = []
    tail = ""
    while True:
        start = index
        while start < size and text[start].isspace():
            start += 1
        if start >= size or text[start] == "]":
            # An empty list, or a trailing comma: neither is a
            # form the writers produce, so neither is preserved.
            return None
        try:
            record, end = decoder.raw_decode(text, start)
        except ValueError:
            return None
        if not isinstance(record, dict) or _entry_key(record) is None:
            return None
        entries.append((start, end, record))
        nxt = end
        while nxt < size and text[nxt].isspace():
            nxt += 1
        if nxt < size and text[nxt] == ",":
            index = nxt + 1
            continue
        if nxt < size and text[nxt] == "]":
            tail = text[end:]
            if not _FORM_TAIL.fullmatch(tail):
                return None
            break
        return None
    head = text[: entries[0][0]]
    if not _FORM_HEAD.fullmatch(head):
        return None
    if len(entries) > 1:
        gap = text[entries[0][1] : entries[1][0]]
        if not _FORM_GAP.fullmatch(gap):
            return None
        for left, right in zip(entries, entries[1:]):
            if not _FORM_GAP.fullmatch(text[left[1] : right[0]]):
                return None
    elif "\n" in head:
        gap = ",\n" + head.rsplit("\n", 1)[-1]
    else:
        gap = ", "
    spans: dict[tuple[str, str], tuple[str, dict]] = {}
    for start, end, record in entries:
        key = _entry_key(record)
        if key is not None:
            spans[key] = (text[start:end], record)
    single_line = all(
        "\n" not in text[start:end] for start, end, _record in entries
    )
    return head, gap, tail, spans, single_line


def _render_entry(record: dict, single_line: bool) -> str:
    """A baseline record rendered as one entry of the file:
    on a single line in the dumps default spacing (the form
    a consumer's single-line entry stands in), or expanded
    at the array's indent, exactly as a whole-payload
    json.dumps(indent=2) renders it."""
    if single_line:
        return json.dumps(record)
    lines = json.dumps(record, indent=2).split("\n")
    return lines[0] + "".join("\n  " + line for line in lines[1:])


def _baseline_text(root: Path, rel: str, payload: list) -> str:
    """The text a re-save writes for payload: the standing
    file's form preserved for everything the save does not
    change (issue #562; see the section header), or the
    whole payload rendered expanded when no standing form
    scans — the writers' historical output."""
    if not payload:
        return "[]\n"
    form = _baseline_form(root, rel)
    if form is None:
        return json.dumps(payload, indent=2) + "\n"
    head, gap, tail, spans, single_line = form
    rendered = []
    for record in payload:
        key = _entry_key(record)
        span = spans.get(key) if key is not None else None
        if span is not None and span[1] == record:
            rendered.append(span[0])
        elif span is not None:
            rendered.append(_render_entry(record, "\n" not in span[0]))
        else:
            rendered.append(_render_entry(record, single_line))
    return head + gap.join(rendered) + tail


def _store_baseline(
    root: Path, rel: str, payload: list, *, landing: bool = False
) -> None:
    """Write payload as the baseline at rel. In the file
    form, the standing file's own form is preserved wherever
    the save changes nothing (issue #562) — the file form
    has no chain to allocate, and a landing derivation over
    it writes the file exactly as a plain save does.

    Where decision records stand (issue #1747), the two
    acts divide (issue #2027's decoupling; the Author's
    division of labor: CI conforms, the merge generates):

    - An in-branch save (landing=False) records the moves
      as claims — one claim per changed entry, the decision
      with no "after" — and writes no baseline file: the
      materialized file is the landing act's output, not
      the branch's payload, and a branch that carried it
      would re-derive it against a moving base at every
      merge-up.
    - The landing store (landing=True, the derivation's
      own save over the merged tree) chains the claims
      standing in the tree first (chain_claims — a refusal
      there refuses the store, in its words), appends the
      derivation's own moves as chained records, and
      materializes the file as the fold's canonical text:
      the records are the write, the file only ever their
      projection, produced in the same act that chained
      them.

    A fold that refuses (a fork standing uncured) refuses
    the save with it, in the fold's own words."""
    if baselinerecords.records_stand(root, rel):
        if not landing:
            _written, problem = baselinerecords.append_claims(
                root, rel, payload
            )
            if problem:
                raise ValueError(problem)
            return
        _chained, problem = baselinerecords.chain_claims(root, rel)
        if problem:
            raise ValueError(problem)
        _written, problem = baselinerecords.append_records(root, rel, payload)
        if problem:
            raise ValueError(problem)
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            baselinerecords.payload_text(payload), encoding="utf-8", newline="\n"
        )
        return
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(_baseline_text(root, rel, payload), encoding="utf-8", newline="\n")


def _recorded_size(record: dict) -> int | None:
    """The judged size a standing record carries, or None when
    the record's "bytes" cannot be read as one. An unreadable
    recorded size is not judged a raise: the strict loaders
    already refuse to judge against such a file, and the
    re-save repairs the record — repairing is not pardoning."""
    value = record.get("bytes")
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None
