"""Size baselines — the warnscan ratchet for the size checks.

Shared by the docs-size and file-cap families (``docssize`` and
``filecap``): a committed JSON baseline records the standing
over-cap files, and the checks ratchet against it. Split out of
``prove.py`` along the check boundaries (issue #307); semantics
unchanged.

The cap checks (file-cap, and the Godot toolset's script-cap)
record duplicate basenames in the same file (issue #338): a
``{"dupe", "paths"}`` record beside the ``{"path", "bytes"}``
ones, judged by the same standing / new / grown / stale split.
Since issue #748 the size checks' baselines also carry the
component tier's records — a ``{"component", "bytes"}`` record
banking a declared subsystem's total — judged by the same
split and guarded by the same never-up discipline.

A baseline is the user's committed record, not the writer's
schema: an entry may carry keys beyond the ones the check
judges by — a per-entry ``note``, say — and a re-save carries
every such key forward untouched (issue #463). Only the values
the re-save exists to update (a size entry's ``bytes``, a dupe
entry's ``paths``) and the entries added or removed under the
checks' standing rules may change; the writers read the
standing file back before they rewrite it so nothing the user
wrote is silently eaten.

Since issue #472 the re-save is also where the ratchet's
"never up" half is enforced: a re-save that would RAISE an
entry (a recorded file's new size above its recorded size, a
recorded dupe standing at paths beyond its recorded set) or
ADD an entry the baseline never recorded is refused in plain
words, unless the save carries an explicit allowance
(--allow-raise with its reason and authorising issue), in
which case the move is written onto the entry it authorises
as a raise record in the entry's ``raises`` list — the record
and the value it authorises in one place, never a separate
ledger. The checks can also judge a standing baseline against
its version at a git ref (--baseline-base), the CI half a
consumer's own pawl script used to carry: upward moves since
the ref must be covered by the raise records standing on the
entries, and the records themselves are append-only while
their entry stands.

Since issue #1747 a baseline may stand in the records form
instead: its decisions version as individual append-only
record files (``baselinerecords``), the JSON file is their
generated fold — unversioned, materialized wherever a
reader stands — and every read in this module (the loaders,
the re-save's carry-forward, the base and change judgements'
anchors at a ref, the landing derivation's claims) reads the
fold wherever records stand, in the tree or at the ref. The
floor a check enforces is unchanged; its expected values
come from the base's records, never from a baseline file a
change carries in its own tree. A baseline with no records
stands in the file form above, untouched.
"""
from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from . import baselinerecords
from .trackedfiles import drop_uncarried


# --------------------------------------------------------------------------
# size baselines — the warnscan ratchet for the size checks (issue #283)
# --------------------------------------------------------------------------

# The demo's warnscan discipline, carried to the two size checks
# whose honest first run on a standing tree FAILs on debt the tree
# already carries: a committed JSON baseline records the standing
# over-cap / over-budget files with their byte sizes, and the check
# ratchets against it. A recorded file standing at exactly its
# recorded size is standing debt — listed in the check's rows as
# always, counted in its fields, but not a failure. Anything the
# baseline does not cover exactly is a failure: a file over the cap
# that the baseline never recorded (new debt), a recorded file that
# GREW past its recorded size (new debt on old debt), and a recorded
# entry that no longer stands — its file shrank under the cap,
# shrank but still stands over it, or vanished — which fails,
# the baseline no longer recording the tree as it stands, so
# the baseline only ever shrinks
# (shrink-only: the doc-dupes allow file's stale-entry rule, the
# warnscan baseline's ratchet, one shape). No baseline file, no
# ratchet: the checks behave exactly as they did before it existed.
# The baseline is data in the tree, written by the check's own
# --save-baseline, never by hand-tuning the caps it ratchets
# against.

FILE_CAP_BASELINE = "design/file-cap-baseline.json"
DOCS_BASELINE = "design/docs-baseline.json"
SCRIPT_CAP_BASELINE = "design/script-cap-baseline.json"


def _standing_payload(root: Path, rel: str) -> tuple[list | None, str]:
    """(payload, problem) for a baseline whose decision
    records stand in the tree (issue #1747): the records'
    fold is the baseline, and a materialized JSON file —
    when one stands at all — is only its copy. A None
    payload with no problem means no records stand and the
    file form governs, exactly as before."""
    if not baselinerecords.records_stand(root, rel):
        return None, ""
    payload, _heads, problem = baselinerecords.fold_baseline(root, rel)
    if payload is not None and not problem:
        payload = drop_uncarried(root, payload)
    return payload, problem


def _records_from_payload(
    data: list,
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """({path: record}, {dupe: record}, {component: record})
    from a parsed baseline payload — the lenient keying
    _prior_records_from_text applies to a text, for callers
    holding the payload itself (a records fold)."""
    sizes: dict[str, dict] = {}
    dupes: dict[str, dict] = {}
    components: dict[str, dict] = {}
    for entry in data:
        if not isinstance(entry, dict):
            continue
        name = entry.get("path")
        if isinstance(name, str) and name:
            sizes[name] = entry
            continue
        name = entry.get("dupe")
        if isinstance(name, str) and name:
            dupes[name] = entry
            continue
        name = entry.get("component")
        if isinstance(name, str) and name:
            components[name] = entry
    return sizes, dupes, components


def _load_size_baseline(
    root: Path, rel: str
) -> tuple[dict[str, int] | None, dict[str, int] | None, str]:
    """({path: bytes} | None, {component: bytes} | None, problem)
    for a size baseline file.

    None maps mean no baseline file stands at rel — the
    ratchet simply does not engage. A file that stands but cannot
    be read as a list of {"path", "bytes"} records (and, since
    issue #748, {"component", "bytes"} records — a declared
    component's banked total, judged by the same split) is a
    problem in plain words: a broken baseline must never
    silently read as no baseline, or the ratchet would acquit
    nothing and the failure would look like new debt everywhere."""
    folded, fold_problem = _standing_payload(root, rel)
    if fold_problem:
        return None, None, fold_problem
    if folded is not None:
        data = folded
    else:
        path = root / rel
        if not path.is_file():
            return None, None, ""
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            return None, None, f"the size baseline at {rel} could not be read: {exc}"
        if not isinstance(data, list):
            return None, None, (
                f"the size baseline at {rel} must be a JSON list of "
                '{"path", "bytes"} and {"component", "bytes"} records'
            )
    entries: dict[str, int] = {}
    components: dict[str, int] = {}
    for index, entry in enumerate(data):
        if isinstance(entry, dict) and "component" in entry:
            if (
                not isinstance(entry.get("component"), str)
                or not entry.get("component")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return None, None, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"component", "bytes"} record naming a component '
                    "and its banked total"
                )
            components[entry["component"]] = entry["bytes"]
            continue
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("path"), str)
            or not entry.get("path")
            or not isinstance(entry.get("bytes"), int)
            or isinstance(entry.get("bytes"), bool)
        ):
            return None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"} record naming a file and its size'
            )
        entries[entry["path"]] = entry["bytes"]
    return entries, components, ""


def _prior_records_from_text(
    text: str,
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """({path: record}, {dupe: record}, {component: record}) —
    the raw records in one baseline text, keyed as
    _prior_baseline_entries keys them.

    The lenient parse both readers share: a text that cannot be
    read as a list of records carries nothing forward."""
    try:
        data = json.loads(text)
    except ValueError:
        return {}, {}, {}
    if not isinstance(data, list):
        return {}, {}, {}
    sizes: dict[str, dict] = {}
    dupes: dict[str, dict] = {}
    components: dict[str, dict] = {}
    for entry in data:
        if not isinstance(entry, dict):
            continue
        name = entry.get("path")
        if isinstance(name, str) and name:
            sizes[name] = entry
            continue
        name = entry.get("dupe")
        if isinstance(name, str) and name:
            dupes[name] = entry
            continue
        name = entry.get("component")
        if isinstance(name, str) and name:
            components[name] = entry
    return sizes, dupes, components


def _prior_baseline_entries(
    root: Path, rel: str
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """({path: record}, {dupe: record}, {component: record}) —
    the raw records standing at rel, for a re-save to carry
    forward (issue #463).

    Lenient where the loaders are strict: a file that stands but
    cannot be read as a list of records carries nothing forward,
    because a re-save is also the remedy for a broken baseline
    and must never refuse to write. Records are keyed by their
    "path" / "dupe" / "component" when it names one; a later
    record for the same name stands over an earlier one, as in
    the loaders."""
    folded, fold_problem = _standing_payload(root, rel)
    if folded is not None:
        return _records_from_payload(folded)
    if fold_problem:
        return {}, {}, {}
    path = root / rel
    if not path.is_file():
        return {}, {}, {}
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return {}, {}, {}
    return _prior_records_from_text(text)


# --------------------------------------------------------------------------
# entry form — a re-save preserves the form of what it does not
# change (issue #562)
# --------------------------------------------------------------------------

# The writers rewrite the whole file on every save, and until
# this issue they rendered it whole too: json.dumps(indent=2)
# over the full payload, so every entry came back in expanded
# multi-line form — including entries the save did not change.
# A baseline diff then carried formatting hunks for debt the
# change never touched (desks hand-reverted them, 13+ times by
# one desk's count), and an entry whose form is load-bearing —
# a consumer's release check requires its allow-note entry to
# stand as a single line — came back expanded and got the
# baseline file itself flagged by the consumer's own scan.
#
# So a re-save now works from the standing file's text: each
# entry's raw span is located in the text (the scan below),
# and an entry whose record the save leaves unchanged is
# written back as its own span, byte for byte. An entry the
# save does change is re-rendered in its span's own form — a
# single-line entry stays a single line, an expanded entry
# stays expanded — and a new entry takes the file's standing
# form: single-line when the file's entries stand single-line,
# expanded otherwise. Only when the standing text does not
# scan as a plain list of records — no file standing, a broken
# file (the re-save is its repair), a shape the scan does not
# recognise — does the writer fall back to rendering the
# whole payload expanded, exactly as it did before. Content
# is untouched by all of this: the loaders judge the parsed
# records, never the form, so no verdict can move.

_FORM_HEAD = re.compile(r"\s*\[\s*")
_FORM_TAIL = re.compile(r"\s*\]\s*")
_FORM_GAP = re.compile(r",\s*")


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


def _store_baseline(root: Path, rel: str, payload: list) -> None:
    """Write payload as the baseline at rel. In the file
    form, the standing file's own form is preserved wherever
    the save changes nothing (issue #562). Where decision
    records stand (issue #1747), the save is recorded first
    — one new record per changed entry, chained from its
    standing head — and the file is then materialized as
    the fold's canonical text: the records are the write,
    the file only ever their projection. A fold that
    refuses (a fork standing uncured) refuses the save with
    it, in the fold's own words."""
    if baselinerecords.records_stand(root, rel):
        _written, problem = baselinerecords.append_records(root, rel, payload)
        if problem:
            raise ValueError(problem)
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            baselinerecords.payload_text(payload), encoding="utf-8"
        )
        return
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(_baseline_text(root, rel, payload), encoding="utf-8")


def _tracked_sizes(
    prior: dict[str, dict],
    over: dict[str, int],
    measured: dict[str, int],
) -> dict[str, int]:
    """{path: size} — the size entries a save writes (issue
    #924): every over-cap file at its measured size, plus
    every recorded entry whose file stands at or over its
    recorded size, at its measured size — the tracked claim.
    A recorded entry whose file has fallen below its recorded
    size and under the cap is not written: its shrink banks
    by the entry's discharge, as a vanished file's does. An
    entry whose recorded size cannot be read is not tracked
    either — the re-save repairs such a record only where
    the file stands over the cap, as before."""
    banked = dict(over)
    for path, record in prior.items():
        if path in banked:
            continue
        recorded = _recorded_size(record)
        now = measured.get(path)
        if recorded is not None and now is not None and now >= recorded:
            banked[path] = now
    return banked


def _write_size_baseline(
    root: Path,
    rel: str,
    over: dict[str, int],
    allowance: tuple[str, str] | None = None,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
) -> list[str]:
    """Write the standing over map as a baseline file: the records
    sorted by path, so the file diffs cleanly as debt is paid down.

    The written entries are the tracked universe (issue
    #924; see _tracked_sizes): the over map plus the recorded
    entries that stand at or over their recorded size, each
    at its measured size — so a save banks a band entry's
    growth under the raise pair instead of writing the
    entry out of the baseline. `measured` is every file the
    owning check walked; unmeasured, the over map alone is
    the universe, as before.

    A record that already stands for a path is carried forward
    whole — only its "bytes" is updated to the measured size —
    so keys the writer does not judge by (a "note", any extra
    annotation) survive the re-save untouched (issue #463).
    The entry's form survives too: an entry the save does not
    change is written back in its standing text, byte for
    byte, so the file's diff is exactly the save's own deltas
    (issue #562; see the entry-form section above).

    `components` is the component tier's measured totals map
    (issue #748): a dict means this save owns the component
    records — they are written after the size records, sorted
    by name, under the same never-up discipline — and None
    means the caller judges no components, so any standing
    component records are carried forward whole, untouched:
    a save that does not own a record kind never eats it.

    Returns the refusal lines when the re-save is refused under
    the never-up ratchet (issue #472; see the raise-records
    section below): an empty list means the file was written."""
    prior, _prior_dupes, prior_components = _prior_baseline_entries(root, rel)
    banked = _tracked_sizes(prior, over, over if measured is None else measured)
    moves: list[tuple[str, int | None, int]] = []
    component_moves: list[tuple[str, int | None, int]] = []
    if _baseline_file_state(root, rel) == "stands":
        moves = _size_raise_moves(prior, banked)
        if components is not None:
            component_moves = _component_raise_moves(
                prior_components, components
            )
    if moves or component_moves:
        if allowance is None:
            return _raise_refusal_lines(
                rel, moves, []
            ) + _component_refusal_lines(rel, component_moves)
        problem = _allowance_problem(allowance)
        if problem:
            return [problem]
    moved = {path: (frm, to) for path, frm, to in moves}
    moved_components = {name: (frm, to) for name, frm, to in component_moves}
    payload = []
    for path in sorted(banked):
        record = dict(prior.get(path) or {"path": path})
        record["path"] = path
        record["bytes"] = banked[path]
        if path in moved:
            frm, to = moved[path]
            record[RAISES_KEY] = [
                *_raises_of(record),
                _raise_record(frm, to, allowance),
            ]
        payload.append(record)
    payload += _component_payload(
        prior_components, components, moved_components, allowance
    )
    try:
        _store_baseline(root, rel, payload)
    except ValueError as exc:
        # The store's refusal (a baseline fold that cannot
        # stand — a genuine conflict among its records
        # among them) is a stated refusal of this save, in
        # the fold's own words on this command's stdout —
        # never an exception escaping to stderr, where a
        # caller reading the refusal whole cannot see it
        # (issue #1874).
        return [str(exc)]
    return []


def _component_payload(
    prior_components: dict[str, dict],
    components: dict[str, int] | None,
    moved: dict[str, tuple[int | None, int]],
    allowance: tuple[str, str] | None,
) -> list[dict]:
    """The component records a baseline write carries, sorted
    by name (issue #748): the measured totals the save owns,
    each standing record carried forward whole with only its
    "bytes" updated and any authorised raise recorded on it
    (the size records' #463/#472 discipline, for totals) — or,
    when the save owns no components (components is None),
    every standing component record carried forward exactly
    as it stands."""
    if components is None:
        return [dict(prior_components[name]) for name in sorted(prior_components)]
    payload = []
    for name in sorted(components):
        record = dict(prior_components.get(name) or {"component": name})
        record["component"] = name
        record["bytes"] = components[name]
        if name in moved:
            frm, to = moved[name]
            record[RAISES_KEY] = [
                *_raises_of(record),
                _raise_record(frm, to, allowance),
            ]
        payload.append(record)
    return payload


def _baseline_split(
    over: dict[str, int],
    baseline: dict[str, int],
    measured: dict[str, int] | None = None,
) -> tuple[dict[str, int], dict[str, int], dict[str, int], dict[str, int]]:
    """(standing, new, grown, stale) of an over map against a baseline.

    standing: recorded, at exactly the recorded size. new: over,
    never recorded. grown: recorded, now larger than recorded.
    stale: recorded, but the file now stands smaller or is
    gone — the entry no longer stands as recorded, and the
    baseline must be re-saved to bank the shrink.

    A recorded entry is judged against the file's measured
    size — `measured`, every file the owning check walked,
    over the cap and under it alike (issue #924) — because
    the entry is a claim on the file wherever it stands
    against its cap: growth inside the band is growth on
    recorded debt, not a shrink, and an unmoved entry under
    the cap stands as recorded. The over map remains the
    universe only for new debt (an unrecorded file is debt
    only where it stands over the cap). Unmeasured defaults
    to the over map — the component tier's form, whose
    totals are always measured whole."""
    if measured is None:
        measured = over
    standing: dict[str, int] = {}
    new: dict[str, int] = {}
    grown: dict[str, int] = {}
    for path, size in over.items():
        if path not in baseline:
            new[path] = size
    for path, recorded in baseline.items():
        now = measured.get(path)
        if now is None:
            continue
        if now == recorded:
            standing[path] = now
        elif now > recorded:
            grown[path] = now
    stale = {
        path: recorded
        for path, recorded in baseline.items()
        if measured.get(path) is None or measured[path] < recorded
    }
    return standing, new, grown, stale


def _baseline_fields(
    fields: dict,
    baseline_rel: str,
    standing: dict,
    new: dict,
    grown: dict,
    stale: dict,
) -> dict:
    """The fields both size checks (docs-size, file-cap) report
    once the baseline has judged the over map: the baseline
    named, the standing debt counted, the new and grown debt
    counted together as unbaselined, the stale records
    counted."""
    return {
        **fields,
        "baseline": baseline_rel,
        "baselined": len(standing),
        "unbaselined": len(new) + len(grown),
        "stale": len(stale),
    }


def _debt_closing_lines(*, growth: bool, shrink: bool) -> list[str]:
    """The closing lines of a baseline report that found debt
    (issue #1243): the red stated as the change's defect, and
    the same-act accommodation named as the build's step —
    never a cure prescribed for the red. A failure text that
    hands the reader the remedy teaches curing after red;
    the declaration belongs to the act that causes the
    growth, in the same commits, re-checked against current
    main before the change is pushed (the dispatch skill's
    same-act rule, in the check's own words)."""
    lines: list[str] = []
    if growth:
        lines.append(
            "The baseline is the standing debt, not a pardon: the "
            "growth above stands undeclared in this change. Growth "
            "is declared in the act that causes it, as one of the "
            "change's own steps — the baseline re-saved with the "
            "raise pair (--allow-raise \"<reason>\" --raise-issue "
            "#<issue>), and the growth checks re-run against "
            "current main before the change is pushed"
        )
    if shrink:
        lines.append(
            "A shrink stands unbanked: it is banked by the change "
            "that made it, as one of that change's own steps, or "
            "at landing, where the baseline is re-derived from "
            "the landed tree"
        )
    return lines


def _baseline_lines(
    check: str,
    rel: str,
    baseline: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    measured: dict[str, int],
) -> list[str]:
    """The ratchet's report lines, shared by both size checks.
    `measured` is every file the check walked (issue #924):
    a stale row names the file's true standing size when it
    stands, and its going only when it is gone."""
    lines = [
        f"baseline: {rel} records {len(baseline)} standing file(s); "
        f"{len(standing)} stand as recorded"
    ]
    for path, size in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"NEW\t{size}\t{path} — over the limit and not in the baseline"
        )
    for path, size in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"GREW\t{size}\t{path} — the baseline records "
            f"{baseline[path]} bytes; growth on baselined debt is new debt"
        )
    for path, recorded in sorted(stale.items()):
        now = measured.get(path)
        if now is not None:
            lines.append(
                f"STALE\t{path} — the baseline records {recorded} bytes, "
                f"the file now stands at {now} bytes"
            )
        else:
            lines.append(
                f"STALE\t{path} — the baseline records {recorded} bytes, "
                "the file is gone"
            )
    lines += _debt_closing_lines(
        growth=bool(new or grown), shrink=bool(stale)
    )
    return lines


# --------------------------------------------------------------------------
# cap baselines — sizes and duplicate basenames in one file (issue #338)
# --------------------------------------------------------------------------

# The cap checks' baselines carry the dupe debt beside the size
# debt: a {"dupe", "paths"} record names a duplicate basename and
# the paths it stands at. The judgement is the size ratchet's
# shape exactly — a recorded dupe standing at exactly its
# recorded paths is standing debt; a dupe the baseline never
# recorded, or a recorded dupe that gained a path, is new debt;
# a recorded dupe whose paths shrank, changed without growing,
# or resolved entirely no longer stands as recorded and is
# stale until the baseline is re-saved, so the file only ever
# shrinks. The docs-size baseline never carries dupe records
# (its writer writes size records only); the loaders are
# separate so each file is read in its own grammar.


def _load_cap_baseline(
    root: Path, rel: str
) -> tuple[
    dict[str, int] | None,
    dict[str, list[str]] | None,
    dict[str, int] | None,
    str,
]:
    """({path: bytes} | None, {basename: [paths]} | None,
    {component: bytes} | None, problem).

    None maps mean no baseline file stands at rel — the ratchet
    simply does not engage. A file that stands but cannot be
    read as a list of {"path", "bytes"}, {"dupe", "paths"} and
    {"component", "bytes"} records (the component tier's banked
    totals, issue #748) is a problem in plain words, on the
    size loader's reasoning: a broken baseline must never
    silently read as no baseline."""
    folded, fold_problem = _standing_payload(root, rel)
    if fold_problem:
        return None, None, None, fold_problem
    if folded is not None:
        data = folded
    else:
        path = root / rel
        if not path.is_file():
            return None, None, None, ""
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            return None, None, None, (
                f"the size baseline at {rel} could not be read: {exc}"
            )
        if not isinstance(data, list):
            return None, None, None, (
                f"the size baseline at {rel} must be a JSON list of "
                '{"path", "bytes"}, {"dupe", "paths"} and '
                '{"component", "bytes"} records'
            )
    sizes: dict[str, int] = {}
    dupes: dict[str, list[str]] = {}
    components: dict[str, int] = {}
    for index, entry in enumerate(data):
        if not isinstance(entry, dict):
            return None, None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"}, {"dupe", "paths"} or '
                '{"component", "bytes"} record'
            )
        if "component" in entry:
            if (
                not isinstance(entry.get("component"), str)
                or not entry.get("component")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return None, None, None, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"component", "bytes"} record naming a component '
                    "and its banked total"
                )
            components[entry["component"]] = entry["bytes"]
        elif "path" in entry or "bytes" in entry:
            if (
                not isinstance(entry.get("path"), str)
                or not entry.get("path")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return None, None, None, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"path", "bytes"} record naming a file and its size'
                )
            sizes[entry["path"]] = entry["bytes"]
        elif "dupe" in entry or "paths" in entry:
            paths = entry.get("paths")
            if (
                not isinstance(entry.get("dupe"), str)
                or not entry.get("dupe")
                or not isinstance(paths, list)
                or not paths
                or any(not isinstance(p, str) or not p for p in paths)
            ):
                return None, None, None, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"dupe", "paths"} record naming a duplicate basename '
                    "and the paths it stands at"
                )
            dupes[entry["dupe"]] = sorted(paths)
        else:
            return None, None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"}, {"dupe", "paths"} or '
                '{"component", "bytes"} record'
            )
    return sizes, dupes, components, ""


def _write_cap_baseline(
    root: Path,
    rel: str,
    over: dict[str, int],
    dupes: dict[str, list[str]],
    allowance: tuple[str, str] | None = None,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
) -> list[str]:
    """Write the standing over map and dupe map as one baseline
    file: size records sorted by path, then dupe records sorted
    by basename with their paths sorted, then the component
    tier's records sorted by name (issue #748), so the file
    diffs cleanly as debt is paid down.

    The size records written are the tracked universe (issue
    #924; see _tracked_sizes and _write_size_baseline):
    `measured` is every file the owning check walked, and
    unmeasured the over map alone is the universe, as before.

    As in the size writer, a record that already stands — for a
    path, or for a duplicate basename — is carried forward whole
    with only the judged value ("bytes" / "paths") updated, so
    a "note" or any other extra key survives the re-save
    untouched (issue #463), in its standing text form as well
    as its content (issue #562). `components` is the component
    tier's measured totals map: a dict means this save owns the
    component records, under the same never-up discipline; None
    means it judges no components, and standing component
    records are carried forward whole (see _component_payload).

    Returns the refusal lines when the re-save is refused under
    the never-up ratchet (issue #472), for any part of the
    file: an empty list means the file was written."""
    prior, prior_dupes, prior_components = _prior_baseline_entries(root, rel)
    banked = _tracked_sizes(prior, over, over if measured is None else measured)
    size_moves: list[tuple[str, int | None, int]] = []
    dupe_moves: list[tuple[str, list[str] | None, list[str]]] = []
    component_moves: list[tuple[str, int | None, int]] = []
    if _baseline_file_state(root, rel) == "stands":
        size_moves = _size_raise_moves(prior, banked)
        dupe_moves = _dupe_raise_moves(prior_dupes, dupes)
        if components is not None:
            component_moves = _component_raise_moves(
                prior_components, components
            )
    if size_moves or dupe_moves or component_moves:
        if allowance is None:
            return _raise_refusal_lines(
                rel, size_moves, dupe_moves
            ) + _component_refusal_lines(rel, component_moves)
        problem = _allowance_problem(allowance)
        if problem:
            return [problem]
    moved_sizes = {path: (frm, to) for path, frm, to in size_moves}
    moved_dupes = {base: (frm, to) for base, frm, to in dupe_moves}
    moved_components = {name: (frm, to) for name, frm, to in component_moves}
    payload = []
    for path in sorted(banked):
        record = dict(prior.get(path) or {"path": path})
        record["path"] = path
        record["bytes"] = banked[path]
        if path in moved_sizes:
            frm, to = moved_sizes[path]
            record[RAISES_KEY] = [
                *_raises_of(record),
                _raise_record(frm, to, allowance),
            ]
        payload.append(record)
    for base in sorted(dupes):
        record = dict(prior_dupes.get(base) or {"dupe": base})
        record["dupe"] = base
        record["paths"] = sorted(dupes[base])
        if base in moved_dupes:
            frm, to = moved_dupes[base]
            record[RAISES_KEY] = [
                *_raises_of(record),
                _raise_record(frm, to, allowance),
            ]
        payload.append(record)
    payload += _component_payload(
        prior_components, components, moved_components, allowance
    )
    try:
        _store_baseline(root, rel, payload)
    except ValueError as exc:
        # As in the size writer: the store's refusal is
        # this save's stated refusal, in its own words
        # (issue #1874).
        return [str(exc)]
    return []


def _dupe_split(
    current: dict[str, list[str]], recorded: dict[str, list[str]]
) -> tuple[
    dict[str, list[str]],
    dict[str, list[str]],
    dict[str, list[str]],
    dict[str, list[str]],
]:
    """(standing, new, grown, stale) of a dupe map against a baseline.

    standing: recorded, at exactly the recorded paths. new: a
    dupe, never recorded. grown: recorded, now standing at more
    paths than recorded (any path beyond the recorded set).
    stale: recorded, but the dupe now stands at fewer paths, at
    different paths with nothing beyond the recorded set, or is
    resolved — the entry no longer stands, and the baseline must
    be re-saved to bank the shrink."""
    standing: dict[str, list[str]] = {}
    new: dict[str, list[str]] = {}
    grown: dict[str, list[str]] = {}
    for base, paths in current.items():
        seen = recorded.get(base)
        if seen is None:
            new[base] = sorted(paths)
        elif set(paths) == set(seen):
            standing[base] = sorted(paths)
        elif set(paths) - set(seen):
            grown[base] = sorted(paths)
    stale = {
        base: sorted(seen)
        for base, seen in recorded.items()
        if base not in standing and base not in grown
        and set(current.get(base, [])) != set(seen)
    }
    return standing, new, grown, stale


def _dupe_baseline_fields(
    fields: dict,
    standing: dict,
    new: dict,
    grown: dict,
    stale: dict,
) -> dict:
    """The dupe half of a cap check's baseline fields: the
    standing dupes counted, the new and grown counted together
    as unbaselined, the stale records counted."""
    return {
        **fields,
        "dupes_baselined": len(standing),
        "dupes_unbaselined": len(new) + len(grown),
        "dupes_stale": len(stale),
    }


def _dupe_baseline_lines(
    check: str,
    rel: str,
    recorded: dict[str, list[str]],
    standing: dict[str, list[str]],
    new: dict[str, list[str]],
    grown: dict[str, list[str]],
    stale: dict[str, list[str]],
    current: dict[str, list[str]],
) -> list[str]:
    """The ratchet's report lines for the dupe half of a cap
    baseline, mirroring the size half's rows."""
    lines = [
        f"baseline dupes: {rel} records {len(recorded)} duplicate "
        f"basename(s); {len(standing)} stand as recorded"
    ]
    for base, paths in sorted(new.items()):
        lines.append(
            f"DUPE-NEW\t{base}\t" + " | ".join(paths)
            + " — duplicate basename not in the baseline"
        )
    for base, paths in sorted(grown.items()):
        lines.append(
            f"DUPE-GREW\t{base}\t" + " | ".join(paths)
            + f" — the baseline records {' | '.join(recorded[base])}; "
            "more paths than recorded is new debt"
        )
    for base, seen in sorted(stale.items()):
        now = current.get(base)
        now_desc = " | ".join(now) if now else "resolved or gone"
        lines.append(
            f"DUPE-STALE\t{base}\t— the baseline records "
            f"{' | '.join(seen)}, the dupe now stands at {now_desc}"
        )
    lines += _debt_closing_lines(
        growth=bool(new or grown), shrink=bool(stale)
    )
    return lines


# --------------------------------------------------------------------------
# component records — the size checks' component tier (issue #748)
# --------------------------------------------------------------------------

# The cap checks judge files one by one, so a subsystem can grow
# without any single file tripping its cap — growth concentrates
# in the subsystem nobody totals (the wound-evidence in Atlas
# ADE's per-component budgets, the prior art this tier borrows;
# ADE's absolute caps are its own scar tissue and are not
# imported: there is no tree cap and no declared component limit
# here). A tree declares components — a package or directory
# set, named in file-cap's routes declaration or docs-size's
# ruleset tiers' home — and the check totals the bytes of the
# files in each set. The total is banked in the check's own
# baseline as a {"component", "bytes"} record and judged by
# the size ratchet's exact shape: the split below is
# _baseline_split over the totals map, so a recorded total
# standing as measured is standing, a declared component the
# baseline never recorded is new, a total grown past its
# recorded bytes is grown, and a recorded total that shrank —
# or whose component is no longer declared — is stale until
# the baseline is re-saved. The save path guards component
# records under the same never-up discipline as size records
# (a rise or a new record is refused without the --allow-raise
# / --raise-issue pair, and an authorised rise records itself
# on the entry). Two standing limits of the machinery carry
# over by shape, as they do for dupe records: the base check
# and the growth ledger judge size entries only, so component
# records are guarded where they are written and judged where
# they are read, not re-judged against a ref.


def _component_raise_moves(
    prior: dict[str, dict], totals: dict[str, int]
) -> list[tuple[str, int | None, int]]:
    """[(name, from, to)] — the upward moves a re-save would
    make in the component records: every declared component
    the baseline never recorded (from is None — a new total
    entering the record) and every recorded component whose
    measured total stands above its recorded total. The size
    half's rule (_size_raise_moves), for totals."""
    moves: list[tuple[str, int | None, int]] = []
    for name in sorted(totals):
        record = prior.get(name)
        if record is None:
            moves.append((name, None, totals[name]))
            continue
        before = _recorded_size(record)
        if before is not None and totals[name] > before:
            moves.append((name, before, totals[name]))
    return moves


def _component_refusal_lines(
    rel: str,
    moves: list[tuple[str, int | None, int]],
) -> list[str]:
    """The never-up refusal for component records, one
    plain-words line per upward move: the remedy first (bring
    the subsystem's total within its recorded claim — split
    the subsystem, or move files out of its set), and the
    deliberate raise standing beside it as the named
    exception, its mechanics unchanged."""
    lines: list[str] = []
    for name, frm, to in moves:
        if frm is None:
            lines.append(
                f"{rel}: the component {name} is a new baseline "
                f"entry at {to} bytes — a new entry is an upward "
                "move, and baselines only ever move down. The "
                "remedy is to bring the subsystem's total down "
                "(split the subsystem, or move files out of its "
                "set); the exception is a deliberate raise, "
                "recorded in this same save with --allow-raise "
                "\"<reason>\" --raise-issue #<issue>."
            )
        else:
            lines.append(
                f"{rel}: the component {name} would rise "
                f"{frm} -> {to} bytes in this re-save — "
                "baselines only ever move down. The remedy is "
                "to bring the subsystem's total within its "
                "recorded claim (split the subsystem, or move "
                "files out of its set); the exception is a "
                "deliberate raise, recorded in this same save "
                "with --allow-raise \"<reason>\" "
                "--raise-issue #<issue>."
            )
    return lines


def _component_baseline_fields(
    fields: dict,
    standing: dict,
    new: dict,
    grown: dict,
    stale: dict,
) -> dict:
    """The component tier's baseline fields: the standing
    totals counted, the new and grown counted together as
    unbaselined, the stale records counted — the dupe half's
    field shape, for totals."""
    return {
        **fields,
        "components_baselined": len(standing),
        "components_unbaselined": len(new) + len(grown),
        "components_stale": len(stale),
    }


def _component_baseline_lines(
    check: str,
    rel: str,
    recorded: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    current: dict[str, int],
) -> list[str]:
    """The ratchet's report lines for a baseline's component
    records, mirroring the dupe half's rows: the component is
    named, never a path — the total is the entry."""
    lines = [
        f"baseline components: {rel} records {len(recorded)} "
        f"component total(s); {len(standing)} stand as recorded"
    ]
    for name, total in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"COMPONENT-NEW\t{total}\t{name} — a declared "
            "component's total is not in the baseline"
        )
    for name, total in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"COMPONENT-GREW\t{total}\t{name} — the baseline "
            f"records {recorded[name]} bytes; growth on a "
            "banked total is new debt"
        )
    for name, banked in sorted(stale.items()):
        now = current.get(name)
        now_desc = f"{now} bytes" if now is not None else "no longer declared"
        lines.append(
            f"COMPONENT-STALE\t{name} — the baseline records "
            f"{banked} bytes, the component now stands at {now_desc}"
        )
    lines += _debt_closing_lines(
        growth=bool(new or grown), shrink=bool(stale)
    )
    return lines


# --------------------------------------------------------------------------
# raise records — the never-up ratchet, enforced (issue #472)
# --------------------------------------------------------------------------

# The ratchet's doctrine was always "the baseline only ever
# shrinks", but until this issue nothing enforced the "never
# up" half on the save path: a re-save overwrote each entry's
# judged value with the current measurement, so a file that
# grew on baselined debt could be pardoned by the very command
# the report lines prescribe as the remedy for a shrink. A
# consumer measured the hole (DepthDriver issue #1730: 33 of
# 58 landings that touched its file-cap baseline raised an
# entry) and guarded it with its own pawl script and a
# hand-kept growth ledger. This section is that guard, in the
# tool, in two halves:
#
# - The save path (the writers above): against the baseline
#   file as it stands before the save, a raise — a recorded
#   entry's judged value moving up, a recorded dupe gaining
#   paths, or any entry the baseline never recorded (new debt
#   entering the record) — is refused in plain words unless
#   the save carries an allowance: --allow-raise "<reason>"
#   with --raise-issue #<issue>. An authorised raise writes
#   its record onto the entry it authorises, as one more
#   object in the entry's "raises" list: {"from", "to",
#   "reason", "issue"}, from/to byte-exact for a size entry
#   (from is null for a new entry), the recorded paths for a
#   dupe. One allowance covers the whole save — one landing,
#   one authorisation — and each raised entry records its own
#   move under it. No baseline standing (the first save, the
#   ratchet engaging) and a baseline that cannot be read as a
#   list of records (the re-save is its repair) are not
#   ratchet moves and are never refused: nothing is being
#   quietly pardoned in either case, because until now the
#   debt stood unrecorded or the check was already failing on
#   the broken file.
#
# - The base check (`baseline_base_problems`, run when a
#   check is given --baseline-base REF): the standing baseline
#   is judged against its version at the ref — the half that
#   catches a baseline edited by hand, which no save path can
#   see. Its rules are the pawl's, translated to records that
#   ride their entries: an entry that fell or vanished passes
#   bare; an entry that rose or appeared since the ref must be
#   covered by raise records added in the change, chaining
#   byte-exact from the value at the ref to the standing
#   value, each with its reason stated and its issue named;
#   a record added with no move under it fails; and the
#   records standing at the ref on an entry that still stands
#   must still stand, unchanged — the history is append-only.
#   Two stated differences from the pawl: the base check
#   judges size entries only (the pawl never judged dupe
#   records either; the save path above does guard dupes,
#   because the writer owns them), and a baseline that does
#   not stand at the ref at all is not judged per-entry — a
#   baseline's introduction lands whole in one reviewed
#   change and the file itself is the record; the per-entry
#   rules bind from the first change after it stands.
#
# What happens to a raise record when its entry later falls:
# while the entry stands, its "raises" list is carried
# forward whole by every re-save (the #463 carry), and the
# base check holds it append-only. When the entry is paid
# off and leaves the baseline, its records leave with it —
# into the baseline file's own committed history, which is
# where the base check reads from. The history is never
# silently erased; it moves from the file's present to its
# past, the same place the pawl's ledger kept it, except the
# record and the value it authorised can never drift apart
# here because they were always the same entry.

RAISES_KEY = "raises"
_ISSUE_REF = re.compile(r"^#\d+$")


def _baseline_file_state(root: Path, rel: str) -> str:
    """"absent" (no baseline file stands at rel), "broken" (a
    file stands but cannot be read as a list of records), or
    "stands". The re-save is the remedy for a broken baseline
    and the engagement of the ratchet for an absent one, so
    the never-up judgement applies only to "stands"."""
    folded, fold_problem = _standing_payload(root, rel)
    if folded is not None:
        return "stands"
    if fold_problem:
        return "broken"
    path = root / rel
    if not path.is_file():
        return "absent"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return "broken"
    return "stands" if isinstance(data, list) else "broken"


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


def _recorded_paths(record: dict) -> list[str] | None:
    """The judged paths a standing dupe record carries, or
    None when its "paths" cannot be read as a non-empty list
    of names — the size half's unreadable rule, for dupes."""
    paths = record.get("paths")
    if (
        isinstance(paths, list)
        and paths
        and all(isinstance(p, str) and p for p in paths)
    ):
        return sorted(paths)
    return None


def _size_raise_moves(
    prior: dict[str, dict], over: dict[str, int]
) -> list[tuple[str, int | None, int]]:
    """[(path, from, to)] — the upward moves a re-save of the
    size baseline would make against the standing records:
    every entry the baseline never recorded (from is None —
    new debt entering the record) and every recorded entry
    whose new size stands above its recorded size. Falls and
    exact standings are not moves."""
    moves: list[tuple[str, int | None, int]] = []
    for path in sorted(over):
        record = prior.get(path)
        if record is None:
            moves.append((path, None, over[path]))
            continue
        before = _recorded_size(record)
        if before is not None and over[path] > before:
            moves.append((path, before, over[path]))
    return moves


def _dupe_raise_moves(
    prior_dupes: dict[str, dict], dupes: dict[str, list[str]]
) -> list[tuple[str, list[str] | None, list[str]]]:
    """[(basename, from, to)] — the upward moves a re-save
    would make in the dupe half: every dupe the baseline never
    recorded, and every recorded dupe standing at paths beyond
    its recorded set (the _dupe_split "grown" shape)."""
    moves: list[tuple[str, list[str] | None, list[str]]] = []
    for base in sorted(dupes):
        record = prior_dupes.get(base)
        if record is None:
            moves.append((base, None, sorted(dupes[base])))
            continue
        before = _recorded_paths(record)
        if before is not None and set(dupes[base]) - set(before):
            moves.append((base, before, sorted(dupes[base])))
    return moves


def _raise_record(frm, to, allowance: tuple[str, str]) -> dict:
    """The record an authorised raise writes onto its entry:
    the move (from/to — byte counts for a size entry, the
    recorded paths for a dupe; from is None for a new entry),
    the reason, and the authorising issue."""
    reason, issue = allowance
    return {
        "from": frm,
        "to": to,
        "reason": reason.strip(),
        "issue": issue.strip(),
    }


def _allowance_problem(allowance: tuple[str, str]) -> str:
    """Why an allowance cannot authorise a raise, or "" — an
    allowance is a reason stated and an issue named, in the
    pawl's record shape; anything less is not a record."""
    reason, issue = allowance
    if not isinstance(reason, str) or not reason.strip():
        return (
            "--allow-raise states no reason: a deliberate raise "
            "lands with its reason written on the entry, or it "
            "does not land. Nothing was written."
        )
    if not isinstance(issue, str) or not _ISSUE_REF.match(issue.strip()):
        return (
            f"--raise-issue must name the authorising issue in "
            f"the form #1234, got {issue!r}: a deliberate raise "
            "lands under an issue a reader can open, or it does "
            "not land. Nothing was written."
        )
    return ""


def _raise_refusal_lines(
    rel: str,
    size_moves: list[tuple[str, int | None, int]],
    dupe_moves: list[tuple[str, list[str] | None, list[str]]],
) -> list[str]:
    """The never-up refusal, one plain-words line per upward
    move the re-save would have made, each naming the baseline,
    the entry, and the old and new values, and the way
    forward: the expected remedy first (trim or split the
    file to within its recorded claim; resolve the
    duplicate), and the raise standing beside it as the
    named exception, its mechanics unchanged. The landing
    derivation's beyond-claim refusal returns these same
    lines, so both surfaces that fire name the remedy."""
    lines: list[str] = []
    for path, frm, to in size_moves:
        if frm is None:
            lines.append(
                f"{rel}: {path} is a new baseline entry at {to} "
                "bytes — a new entry is an upward move, and "
                "baselines only ever move down. The remedy is "
                "to trim or split the file so it measures "
                "under the limit; the exception is a "
                "deliberate raise, recorded in this same save "
                "with --allow-raise \"<reason>\" "
                "--raise-issue #<issue>."
            )
        else:
            lines.append(
                f"{rel}: {path} would rise {frm} -> {to} bytes "
                "in this re-save — baselines only ever move "
                "down. The remedy is to trim or split the "
                "file so it measures within its recorded "
                "claim; the exception is a deliberate raise, "
                "recorded in this same save with "
                "--allow-raise \"<reason>\" --raise-issue #<issue>."
            )
    for base, frm, to in dupe_moves:
        if frm is None:
            lines.append(
                f"{rel}: {base} is a new duplicate-basename "
                f"entry ({' | '.join(to)}) — a new entry is an "
                "upward move, and baselines only ever move "
                "down. The remedy is to resolve the "
                "duplicate; the exception is a deliberate "
                "raise, recorded in this same save with "
                "--allow-raise "
                "\"<reason>\" --raise-issue #<issue>."
            )
        else:
            lines.append(
                f"{rel}: the duplicate basename {base} would "
                f"stand at more paths than recorded "
                f"({' | '.join(frm)} -> {' | '.join(to)}) in "
                "this re-save — baselines only ever move down. "
                "The remedy is to resolve the added paths; "
                "the exception is a deliberate raise, "
                "recorded in this same save with "
                "--allow-raise \"<reason>\" --raise-issue #<issue>."
            )
    return lines


def _raise_refusal_remedy(allowance: tuple[str, str] | None) -> str:
    """The remedy a never-up refusal's RESULT fields carry
    (issue #561): one plain-words line naming the way forward,
    in the refusal lines' own words, so the surface an agent
    reads at the point of failure — the RESULT line, and the
    CI summary rendered from it — names the remedy itself
    instead of leaving it in the body lines the machinery
    files into the detail log.

    With no allowance standing, the remedy is the refusal
    lines' own: trim or split the file so it measures
    within its recorded claim, or record the deliberate
    raise — the exception — in the same save with the two
    flags. With an allowance standing, the refusal was the
    allowance's own shape, and the remedy is the record
    shape it must take."""
    if allowance is None:
        return (
            'trim or split the file so it measures within '
            'its recorded claim, or record the deliberate '
            'raise — the exception — in this same save '
            'with --allow-raise "<reason>" --raise-issue '
            '#<issue>'
        )
    return (
        'state the allowance in the record shape: '
        '--allow-raise "<reason>" with the reason written, '
        'and --raise-issue #1234 naming the authorising issue'
    )


def _raises_of(record: dict) -> list:
    """The raise records standing on a baseline entry (its
    "raises" list), as a list — anything else reads as no
    records standing. The records themselves are judged by
    the base check, not assumed well-formed here."""
    raises = record.get(RAISES_KEY)
    return list(raises) if isinstance(raises, list) else []


def _canon(record) -> str:
    return json.dumps(record, sort_keys=True)


def _size_raise_record_problem(record) -> str:
    """Why a raise record on a size entry cannot stand, or ""
    — the pawl's record validation: from is a byte count or
    null (a new entry), to is a byte count, the reason is
    stated, the issue is named in the form #1234."""
    if not isinstance(record, dict):
        return "it is not a record object"
    frm, to = record.get("from"), record.get("to")
    if not (frm is None or (isinstance(frm, int) and not isinstance(frm, bool))):
        return "its from is neither a byte count nor null (a new entry)"
    if not isinstance(to, int) or isinstance(to, bool):
        return "its to is not a byte count"
    if not isinstance(record.get("reason"), str) or not record["reason"].strip():
        return "it states no reason"
    if not isinstance(record.get("issue"), str) or not _ISSUE_REF.match(
        record["issue"]
    ):
        return "it names no authorising issue (in the form #1234)"
    return ""


def _parse_size_records_text(
    text: str, rel: str
) -> tuple[dict[str, int] | None, dict[str, dict] | None, str]:
    """({path: bytes} | None, {path: record} | None, problem)
    for baseline text read from somewhere other than the tree
    (a git ref, for the base check). Dupe and component
    records are skipped — the base check judges size entries
    only, as the pawl did; anything else unreadable is a
    problem in plain words, on the loaders' reasoning."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        return None, None, f"the size baseline at {rel} could not be read: {exc}"
    if not isinstance(data, list):
        return None, None, (
            f"the size baseline at {rel} must be a JSON list of "
            '{"path", "bytes"} records, one per standing file'
        )
    entries: dict[str, int] = {}
    records: dict[str, dict] = {}
    for index, entry in enumerate(data):
        if isinstance(entry, dict) and "path" not in entry and (
            "dupe" in entry or "component" in entry
        ):
            continue
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("path"), str)
            or not entry.get("path")
            or not isinstance(entry.get("bytes"), int)
            or isinstance(entry.get("bytes"), bool)
        ):
            return None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"} record naming a file and its size'
            )
        entries[entry["path"]] = entry["bytes"]
        records[entry["path"]] = entry
    return entries, records, ""


def _entry_base_problems(
    rel: str,
    ref: str,
    path: str,
    base_bytes: int | None,
    cur_bytes: int,
    base_record: dict,
    cur_record: dict,
) -> list[str]:
    """The base check's verdict on one size entry standing in
    the tree: its raise records against the move between the
    ref and now (see the section header for the rules)."""
    problems: list[str] = []
    base_raises = _raises_of(base_record)
    cur_raises = _raises_of(cur_record)
    by_canon: dict[str, dict] = {}
    for record in base_raises + cur_raises:
        if isinstance(record, dict):
            by_canon.setdefault(_canon(record), record)
    base_count = Counter(_canon(r) for r in base_raises)
    cur_count = Counter(_canon(r) for r in cur_raises)
    for canon in (base_count - cur_count).elements():
        record = by_canon.get(canon) or {}
        problems.append(
            f"{rel}: the raise record ({path} "
            f"{record.get('from')} -> {record.get('to')}) stood at "
            f"{ref} and was edited or removed — raise records are "
            "append-only while their entry stands; land a "
            "correction as a new record"
        )
    remaining = Counter(base_count)
    added: list = []
    for record in cur_raises:
        canon = _canon(record)
        if remaining[canon] > 0:
            remaining[canon] -= 1
        else:
            added.append(record)
    rose = base_bytes is None or cur_bytes > base_bytes
    if not rose:
        if added:
            problems.append(
                f"{rel}: a raise record was added to {path} in "
                f"this change, but the entry did not rise since "
                f"{ref} (it stands at {cur_bytes} bytes) — "
                "records land with their move, never ahead of it"
            )
        return problems
    expected = base_bytes
    covered = True
    for record in added:
        why = _size_raise_record_problem(record)
        if why:
            problems.append(
                f"{rel}: the raise record added for {path} in "
                f"this change cannot stand: {why}"
            )
            covered = False
            break
        if record.get("from") != expected:
            covered = False
            break
        expected = record.get("to")
    if covered and expected != cur_bytes:
        covered = False
    if not covered:
        frm_desc = (
            "no entry" if base_bytes is None else f"{base_bytes} bytes"
        )
        problems.append(
            f"{rel}: {path} rose from {frm_desc} to {cur_bytes} "
            f"bytes since {ref} with no raise record covering "
            "the move — record it in the same change (re-save "
            "with --allow-raise \"<reason>\" --raise-issue "
            "#<issue>), or bring the file down instead"
        )
    return problems


def _claimed_entry_problems(
    rel: str,
    ref: str,
    path: str,
    base_bytes: int | None,
    cur_bytes: int,
    base_record: dict,
    cur_record: dict,
    anchor_bytes: int | None,
    anchor_record: dict,
) -> list[str]:
    """The change judgement's scoped verdict on one size
    entry's claim (issue #1243): _entry_base_problems' rules
    with the two legs that taxed the base's own movement
    re-anchored. The append-only leg judges the claim against
    the records that stood at the change's merge base — a
    record the base gained after the merge base is the
    landing's, not the claim's, while a record that stood at
    the merge base and is missing from the claim remains the
    pardon problem. The chain leg accepts a chain that starts
    at any waypoint of the entry's own recorded history — the
    value at the ref, the value at the merge base, or any
    from/to the standing records name — provided the claim's
    added records chain continuously from there to the
    claimed value; every byte of the claim's move stays
    recorded, and what stops being taxed is the base's own
    declared movement between the merge base and the ref."""
    problems: list[str] = []
    base_raises = _raises_of(base_record)
    anchor_raises = _raises_of(anchor_record)
    cur_raises = _raises_of(cur_record)
    by_canon: dict[str, dict] = {}
    for record in anchor_raises + base_raises + cur_raises:
        if isinstance(record, dict):
            by_canon.setdefault(_canon(record), record)
    anchor_count = Counter(_canon(r) for r in anchor_raises)
    cur_count = Counter(_canon(r) for r in cur_raises)
    for canon in (anchor_count - cur_count).elements():
        record = by_canon.get(canon) or {}
        problems.append(
            f"{rel}: the raise record ({path} "
            f"{record.get('from')} -> {record.get('to')}) stood at "
            f"the merge base of this change and {ref} and was "
            "edited or removed — raise records are append-only "
            "while their entry stands; land a correction as a "
            "new record"
        )
    base_count = Counter(_canon(r) for r in base_raises)
    remaining = Counter(base_count)
    added: list = []
    for record in cur_raises:
        canon = _canon(record)
        if remaining[canon] > 0:
            remaining[canon] -= 1
        else:
            added.append(record)
    waypoints: set = {base_bytes, anchor_bytes}
    for record in base_raises + anchor_raises:
        if isinstance(record, dict):
            waypoints.add(record.get("from"))
            waypoints.add(record.get("to"))
    expected = None
    covered = True
    for index, record in enumerate(added):
        why = _size_raise_record_problem(record)
        if why:
            problems.append(
                f"{rel}: the raise record added for {path} in "
                f"this change cannot stand: {why}"
            )
            covered = False
            break
        if index == 0:
            if record.get("from") not in waypoints:
                covered = False
                break
        elif record.get("from") != expected:
            covered = False
            break
        expected = record.get("to")
    if covered and expected != cur_bytes:
        covered = False
    if not covered:
        frm_desc = (
            "no entry" if base_bytes is None else f"{base_bytes} bytes"
        )
        problems.append(
            f"{rel}: {path} rose from {frm_desc} to {cur_bytes} "
            f"bytes since {ref} with no raise record covering "
            "the move — record it in the same change (re-save "
            "with --allow-raise \"<reason>\" --raise-issue "
            "#<issue>), or bring the file down instead"
        )
    return problems


def baseline_base_problems(root: Path, rel: str, ref: str) -> list[str]:
    """The base check (issue #472): the standing size baseline
    at rel judged against its version at the git ref — the
    problem lines, empty for a pass. Size entries only, as
    the pawl judged. A base that cannot be read is a failure
    in plain words, never a silent pass; a baseline that does
    not stand at the ref is not judged (its introduction is
    the record — see the section header)."""
    try:
        probe = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "--quiet",
             f"{ref}^{{commit}}"],
            capture_output=True,
            text=True,
        )
    except OSError:
        return [
            f"{rel}: the baseline base {ref!r} could not be read "
            "— git itself could not be run on this machine, so "
            "the standing baseline cannot be judged against it."
        ]
    if probe.returncode != 0:
        return [
            f"{rel}: the baseline base {ref!r} could not be read "
            "— no commit by that name in this tree's git "
            "history, so the standing baseline cannot be judged "
            "against it. Pass a ref that resolves (a merge "
            "base, a branch, a commit)."
        ]
    # The base's expected values come from the base's own
    # records when records stand there (issue #1747): the
    # fold at the ref, never this tree's copy of the file —
    # a change carrying a raised baseline in its own tree
    # is judged against what the base recorded, and its
    # hand-written file is not read at all.
    base_fold, base_fold_problem = baselinerecords.fold_baseline_at_ref(
        root, rel, ref
    )
    if base_fold_problem:
        return [f"at the baseline base {ref}: {base_fold_problem}"]
    if base_fold is not None:
        base_text = baselinerecords.payload_text(base_fold)
    else:
        try:
            show = subprocess.run(
                ["git", "-C", str(root), "show", f"{ref}:{rel}"],
                capture_output=True,
                text=True,
            )
        except OSError:
            return [
                f"{rel}: the baseline base {ref!r} could not be read "
                "— git itself could not be run on this machine, so "
                "the standing baseline cannot be judged against it."
            ]
        if show.returncode != 0:
            return []
        base_text = show.stdout
    base_entries, base_records, problem = _parse_size_records_text(
        base_text, rel
    )
    if problem:
        return [f"at the baseline base {ref}: {problem}"]
    cur_fold, cur_fold_problem = _standing_payload(root, rel)
    if cur_fold_problem:
        return [cur_fold_problem]
    if cur_fold is not None:
        cur_text = baselinerecords.payload_text(cur_fold)
    else:
        target = root / rel
        if not target.is_file():
            return [
                f"{rel} stood at {ref} and is gone in this change — "
                "deleting a baseline disarms its cap; re-save "
                "instead"
            ]
        try:
            cur_text = target.read_text(encoding="utf-8-sig")
        except OSError as exc:
            return [f"the size baseline at {rel} could not be read: {exc}"]
    cur_entries, cur_records, problem = _parse_size_records_text(cur_text, rel)
    if problem:
        return [problem]
    problems: list[str] = []
    for path in sorted(cur_entries):
        problems += _entry_base_problems(
            rel,
            ref,
            path,
            (base_entries or {}).get(path),
            cur_entries[path],
            (base_records or {}).get(path) or {},
            (cur_records or {}).get(path) or {},
        )
    return problems


# --------------------------------------------------------------------------
# change judgement — a change judged against the base's baselines
# (issue #873)
# --------------------------------------------------------------------------

# The standing judgement reads the baseline file standing in the
# tree being judged — on a branch, the branch's own banked copy.
# That made the baseline branch content: a change that moved a
# measured file re-banked in its own PR, against the base the
# branch last merged, and every sibling landing restaled the
# copy, so an open PR paid merge-main-in + re-derive cycles for
# state it never touched (in the 40 commits the audit read, the
# two baselines changed 18 times between them). The derivation
# belongs at landing (the section below); the PR-time half is
# this section: a change is judged against the baseline as it
# stands at the change's base ref, plus the change's own
# measured deltas — never against a branch-banked copy.
#
# The anchor is the base's baseline, read out of git. The
# working file is read only as CLAIMS: an entry the change
# banked upward (a deliberate raise, recorded with the
# --allow-raise / --raise-issue pair) raises the effective
# recorded value for that entry, but only where the claim's
# raise records chain from the base value to the claimed value
# — the base check's per-entry rule (_entry_base_problems),
# applied to the claim instead of the file. An upward claim
# with no covering record is a problem in the pawl's words: an
# unrecorded pardon is a pardon whoever writes it. Entries the
# working copy shrank, dropped or never touched claim nothing
# and are ignored: the landed file is re-derived at landing
# from the landed tree, so a branch copy's staleness is not a
# fact about the change.
#
# Against the effective baseline the split is the standing
# split, with one verdict changed: NEW and GREW are the
# change's own debt — measured growth the base does not record
# and no valid claim covers — and they fail, because landing
# the change would add them to the base's debt. STALE (the
# base records debt this tree no longer stands over) is
# reported and never taxed: whether the shrink is the change's
# own work or a sibling landing's, it banks at landing, not in
# this change. A baseline the change deletes while one stands
# at the base is a problem — deleting a baseline disarms its
# cap, and the file's future is the landing derivation, never
# deletion. A baseline the change INTRODUCES (none stands at
# the base) is judged against its own record, as the base
# check rules an introduction: the file itself is the record,
# and its entries are the change's claims entire.
#
# The claim judgement is scoped to the change's own moves
# (issue #1243): the base ref moves while a change stands
# open, and two legs of the strict per-entry rule taxed the
# claim for the base's own declared movement — the chain had
# to start at the base's value as it stands when the check
# runs, so a sibling landing's banked raise broke an honest
# claim's chain; and the append-only leg taxed the claim for
# records the base gained after the claim was written. The
# scoped rule (_claimed_entry_problems): a claim's added
# records cover their move where they chain continuously
# from any waypoint of the base entry's own recorded history
# (its standing value, or any from/to its records name) to
# the claimed value, and the append-only leg judges the
# claim against the records that stood at the merge base of
# the change and the ref — records the base gained after the
# merge base are the landing's, not the claim's, while a
# record that stood at the merge base and is missing from
# the claim remains the pardon problem. Where no merge base
# can be read, the strict rule stands as it was. The standing
# base check (--baseline-base) is untouched: there the two
# files are one branch's own history, and both legs are the
# pardon catch they were built as. Nothing the scoping
# stands down is lost — the landing derivation re-derives
# the baseline from the landed tree against the union of
# claims, on the tree that actually lands.


def _records_from_text(
    text: str, rel: str, *, dupes: bool
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict], str]:
    """({path: record}, {dupe: record}, {component: record},
    problem) — the raw records in a baseline text read from
    somewhere other than the tree (a git ref), validated in
    the grammar of the baseline's owning check: dupes=True is
    the cap grammar (size, dupe and component records),
    dupes=False the size grammar (size and component records).
    The strict loaders' rules over a text — a record outside
    the grammar is a problem in plain words, never a silent
    skip: a base that cannot be read cannot anchor a
    judgement."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {}, {}, {}, f"the size baseline at {rel} could not be read: {exc}"
    if not isinstance(data, list):
        return {}, {}, {}, (
            f"the size baseline at {rel} must be a JSON list of "
            '{"path", "bytes"} and {"component", "bytes"} records'
            if not dupes
            else f"the size baseline at {rel} must be a JSON list of "
            '{"path", "bytes"}, {"dupe", "paths"} and '
            '{"component", "bytes"} records'
        )
    sizes: dict[str, dict] = {}
    dupe_records: dict[str, dict] = {}
    components: dict[str, dict] = {}
    for index, entry in enumerate(data):
        if isinstance(entry, dict) and "component" in entry:
            if (
                not isinstance(entry.get("component"), str)
                or not entry.get("component")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return {}, {}, {}, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"component", "bytes"} record naming a component '
                    "and its banked total"
                )
            components[entry["component"]] = entry
            continue
        if not dupes:
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("path"), str)
                or not entry.get("path")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return {}, {}, {}, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"path", "bytes"} record naming a file and its size'
                )
            sizes[entry["path"]] = entry
            continue
        if not isinstance(entry, dict):
            return {}, {}, {}, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"}, {"dupe", "paths"} or '
                '{"component", "bytes"} record'
            )
        if "path" in entry or "bytes" in entry:
            if (
                not isinstance(entry.get("path"), str)
                or not entry.get("path")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return {}, {}, {}, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"path", "bytes"} record naming a file and its size'
                )
            sizes[entry["path"]] = entry
        elif "dupe" in entry or "paths" in entry:
            paths = entry.get("paths")
            if (
                not isinstance(entry.get("dupe"), str)
                or not entry.get("dupe")
                or not isinstance(paths, list)
                or not paths
                or any(not isinstance(p, str) or not p for p in paths)
            ):
                return {}, {}, {}, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"dupe", "paths"} record naming a duplicate basename '
                    "and the paths it stands at"
                )
            dupe_records[entry["dupe"]] = entry
        else:
            return {}, {}, {}, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"}, {"dupe", "paths"} or '
                '{"component", "bytes"} record'
            )
    return sizes, dupe_records, components, ""


def _baseline_records_at_ref(
    root: Path, rel: str, ref: str, *, dupes: bool
) -> tuple[tuple[dict[str, dict], dict[str, dict], dict[str, dict]] | None, str]:
    """((size records, dupe records, component records) | None,
    problem) — the baseline's raw records as they stand at a
    git ref, for the change judgement to anchor on. None means
    no baseline stands at the ref. A ref that does not
    resolve, or git itself unrunnable, is a problem in plain
    words: an anchor that cannot be read must refuse the
    judgement, never guess at one."""
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"]
    )
    if code == -1:
        return None, (
            f"{rel}: the change base {ref!r} could not be read "
            "— git itself could not be run on this machine, so "
            "the base's baseline cannot anchor the judgement."
        )
    if code != 0:
        return None, (
            f"{rel}: the change base {ref!r} could not be read "
            "— no commit by that name in this tree's git "
            "history, so the base's baseline cannot anchor the "
            "judgement. Pass a ref that resolves (the base "
            "branch, a merge base, a commit)."
        )
    folded, fold_problem = baselinerecords.fold_baseline_at_ref(
        root, rel, ref
    )
    if fold_problem:
        return None, fold_problem
    if folded is not None:
        f_sizes, f_dupes, f_components, f_problem = _records_from_text(
            baselinerecords.payload_text(folded), rel, dupes=dupes
        )
        if f_problem:
            return None, f"at the change base {ref}: {f_problem}"
        return (f_sizes, f_dupes, f_components), ""
    code, text = _git_lines(root, ["show", f"{ref}:{rel}"])
    if code != 0:
        return None, ""
    sizes, dupe_records, components, problem = _records_from_text(
        text, rel, dupes=dupes
    )
    if problem:
        return None, f"at the change base {ref}: {problem}"
    return (sizes, dupe_records, components), ""


def _merge_base_ref(root: Path, ref: str) -> str | None:
    """The merge base of HEAD and ref in root's git, as a
    commit sha — None where git cannot be run or the two
    share no ancestor. The change judgement's scoping anchor
    (issue #1243): what stood where the change diverged."""
    code, out = _git_lines(root, ["merge-base", "HEAD", ref])
    if code != 0:
        return None
    lines = out.strip().splitlines()
    sha = lines[0].strip() if lines else ""
    return sha or None


def _claimed_size_map(
    rel: str,
    ref: str,
    base_records: dict[str, dict],
    claim_records: dict[str, dict],
    anchor_records: dict[str, dict] | None = None,
) -> tuple[dict[str, int], list[str]]:
    """({name: bytes}, problems) — the base's recorded sizes
    for one record kind (files, or the component tier's
    totals), with each upward claim applied where its raise
    records cover the move. The coverage rule is the base
    check's per-entry one (_entry_base_problems): records
    chaining from the base value to the claimed value, the
    history append-only. A claim the records do not cover
    stands as the pawl's problems and raises nothing.

    With anchor_records standing (the baseline's records at
    the change's merge base, issue #1243), the scoped rule
    (_claimed_entry_problems) judges instead: the claim is
    taxed for its own moves, not for the base's declared
    movement after the merge base."""
    effective: dict[str, int] = {}
    for name, record in base_records.items():
        size = _recorded_size(record)
        if size is not None:
            effective[name] = size
    problems: list[str] = []
    for name in sorted(claim_records):
        claim = _recorded_size(claim_records[name])
        if claim is None:
            continue
        base_size = effective.get(name)
        if base_size is not None and claim <= base_size:
            continue
        if anchor_records is None:
            entry_problems = _entry_base_problems(
                rel,
                ref,
                name,
                base_size,
                claim,
                base_records.get(name) or {},
                claim_records[name],
            )
        else:
            anchor_record = anchor_records.get(name) or {}
            entry_problems = _claimed_entry_problems(
                rel,
                ref,
                name,
                base_size,
                claim,
                base_records.get(name) or {},
                claim_records[name],
                _recorded_size(anchor_record),
                anchor_record,
            )
        if entry_problems:
            problems += entry_problems
        else:
            effective[name] = claim
    return effective, problems


def _dupe_raise_record_problem(record) -> str:
    """Why a raise record on a dupe entry cannot stand, or ""
    — the size record's validation (_size_raise_record_problem)
    for path lists: from is a list of paths or null (a new
    entry), to is a list of paths, the reason is stated, the
    issue is named in the form #1234."""
    if not isinstance(record, dict):
        return "it is not a record object"
    frm, to = record.get("from"), record.get("to")

    def _paths(value) -> bool:
        return (
            isinstance(value, list)
            and bool(value)
            and all(isinstance(p, str) and p for p in value)
        )

    if not (frm is None or _paths(frm)):
        return "its from is neither a list of paths nor null (a new entry)"
    if not _paths(to):
        return "its to is not a list of paths"
    if not isinstance(record.get("reason"), str) or not record["reason"].strip():
        return "it states no reason"
    if not isinstance(record.get("issue"), str) or not _ISSUE_REF.match(
        record["issue"]
    ):
        return "it names no authorising issue (in the form #1234)"
    return ""


def _dupe_claim_problems(
    rel: str,
    ref: str,
    name: str,
    base_paths: list[str] | None,
    cur_paths: list[str],
    base_record: dict,
    cur_record: dict,
    anchor_record: dict | None = None,
) -> list[str]:
    """The base check's verdict on one dupe entry's claim (see
    _entry_base_problems, whose rules these are, for paths):
    the raise records standing on the change's entry against
    the move between the base's recorded paths and the claimed
    ones — append-only history, and added records chaining
    from the base's paths to the claimed paths, each with its
    reason stated and its issue named.

    With an anchor record standing (the entry's record at the
    change's merge base, issue #1243), the size rule's scoping
    applies in path form: the append-only leg judges the claim
    against the merge base's records, and the chain may start
    at any waypoint path-set the entry's standing records
    name, provided it chains continuously to the claim."""
    problems: list[str] = []
    base_raises = _raises_of(base_record)
    cur_raises = _raises_of(cur_record)
    scoped = anchor_record is not None
    anchor_raises = _raises_of(anchor_record) if scoped else []
    by_canon: dict[str, dict] = {}
    for record in anchor_raises + base_raises + cur_raises:
        if isinstance(record, dict):
            by_canon.setdefault(_canon(record), record)
    base_count = Counter(_canon(r) for r in base_raises)
    cur_count = Counter(_canon(r) for r in cur_raises)
    removed_count = (
        Counter(_canon(r) for r in anchor_raises)
        if scoped
        else base_count
    )
    for canon in (removed_count - cur_count).elements():
        record = by_canon.get(canon) or {}
        frm = record.get("from")
        frm_desc = " | ".join(frm) if isinstance(frm, list) else "no entry"
        to = record.get("to")
        to_desc = " | ".join(to) if isinstance(to, list) else "?"
        stood_at = (
            f"the merge base of this change and {ref}"
            if scoped
            else ref
        )
        problems.append(
            f"{rel}: the raise record ({name} "
            f"{frm_desc} -> {to_desc}) stood at "
            f"{stood_at} and was edited or removed — raise records are "
            "append-only while their entry stands; land a "
            "correction as a new record"
        )
    remaining = Counter(base_count)
    added: list = []
    for record in cur_raises:
        canon = _canon(record)
        if remaining[canon] > 0:
            remaining[canon] -= 1
        else:
            added.append(record)

    def _path_key(paths) -> tuple | None:
        return tuple(sorted(paths)) if isinstance(paths, list) else None

    waypoints: set = set()
    if scoped:
        waypoints.add(_path_key(base_paths))
        waypoints.add(_path_key(_recorded_paths(anchor_record or {})))
        for record in base_raises + anchor_raises:
            if isinstance(record, dict):
                waypoints.add(_path_key(record.get("from")))
                waypoints.add(_path_key(record.get("to")))
    expected = base_paths
    covered = True
    for index, record in enumerate(added):
        why = _dupe_raise_record_problem(record)
        if why:
            problems.append(
                f"{rel}: the raise record added for {name} in "
                f"this change cannot stand: {why}"
            )
            covered = False
            break
        frm_list = _path_key(record.get("from"))
        if index == 0 and scoped:
            if frm_list not in waypoints:
                covered = False
                break
        elif frm_list != _path_key(expected):
            covered = False
            break
        expected = sorted(record.get("to") or [])
    if covered and expected != cur_paths:
        covered = False
    if not covered:
        frm_desc = (
            "no entry" if base_paths is None else " | ".join(base_paths)
        )
        problems.append(
            f"{rel}: {name} rose from {frm_desc} to "
            f"{' | '.join(cur_paths)} since {ref} with no raise "
            "record covering the move — record it in the same "
            "change (re-save with --allow-raise \"<reason>\" "
            "--raise-issue #<issue>), or resolve the duplicate "
            "instead"
        )
    return problems


def change_baseline(
    root: Path, rel: str, ref: str, *, dupes: bool, components: bool = True
) -> tuple[
    str,
    dict[str, int] | None,
    dict[str, list[str]] | None,
    dict[str, int] | None,
    list[str],
    str,
]:
    """(state, sizes, dupe paths, component totals, problems,
    problem) — the effective baseline a change is judged
    against under --change-base (see the section header).
    dupes selects the cap grammar and the dupe claims;
    components=False leaves the component tier's claims
    unjudged and its totals standing as read (script-cap's
    form: it carries totals it does not judge).

    state is "anchored" (a baseline stands at the ref; the
    maps are its values raised by the change's valid claims),
    "introduced" (none stands at the ref and the change's own
    file stands: the maps are the file's own values, the
    introduction judged as its own record), or "absent" (no
    baseline stands at the ref or in the tree: the maps are
    None and the ratchet does not engage, exactly as a tree
    with no baseline judges today). problems are the claim
    problems (an upward claim its records do not cover; a
    baseline deleted under a standing base) — the judgement
    fails on them beside its own new and grown debt. problem
    is the hard failure: the ref cannot be read, or the
    baseline standing at it cannot be parsed — the caller
    refuses the run on it, in its words."""
    base, problem = _baseline_records_at_ref(root, rel, ref, dupes=dupes)
    if problem:
        return "", None, None, None, [], problem
    # The scoping anchor (issue #1243): the baseline's records
    # at the merge base of HEAD and the ref, read where a merge
    # base can be read at all. An anchor that cannot be read
    # (no merge base, an unparseable baseline standing there)
    # leaves the claim judgement in its strict form — the
    # scoping engages only on a read anchor, never on a guess.
    anchor_sizes: dict[str, dict] | None = None
    anchor_dupes: dict[str, dict] | None = None
    anchor_components: dict[str, dict] | None = None
    if base is not None:
        merge_base = _merge_base_ref(root, ref)
        if merge_base is not None:
            anchor, anchor_problem = _baseline_records_at_ref(
                root, rel, merge_base, dupes=dupes
            )
            if not anchor_problem:
                if anchor is None:
                    anchor_sizes, anchor_dupes, anchor_components = (
                        {},
                        {},
                        {},
                    )
                else:
                    anchor_sizes, anchor_dupes, anchor_components = anchor
    claim_sizes, claim_dupes, claim_components = _prior_baseline_entries(
        root, rel
    )
    working_stands = (root / rel).is_file() or baselinerecords.records_stand(
        root, rel
    )
    if base is None:
        if not working_stands:
            return "absent", None, None, None, [], ""
        sizes: dict[str, int] = {}
        for name, record in claim_sizes.items():
            size = _recorded_size(record)
            if size is not None:
                sizes[name] = size
        dupe_map: dict[str, list[str]] = {}
        if dupes:
            for name, record in claim_dupes.items():
                paths = _recorded_paths(record)
                if paths is not None:
                    dupe_map[name] = paths
        components: dict[str, int] = {}
        for name, record in claim_components.items():
            size = _recorded_size(record)
            if size is not None:
                components[name] = size
        return "introduced", sizes, dupe_map, components, [], ""
    base_sizes, base_dupes, base_components = base
    base_size_map: dict[str, int] = {}
    for name, record in base_sizes.items():
        size = _recorded_size(record)
        if size is not None:
            base_size_map[name] = size
    base_dupe_map: dict[str, list[str]] = {}
    for name, record in base_dupes.items():
        paths = _recorded_paths(record)
        if paths is not None:
            base_dupe_map[name] = paths
    base_component_map: dict[str, int] = {}
    for name, record in base_components.items():
        size = _recorded_size(record)
        if size is not None:
            base_component_map[name] = size
    if not working_stands:
        return (
            "anchored",
            base_size_map,
            base_dupe_map,
            base_component_map,
            [
                f"{rel} stood at {ref} and is gone in this "
                "change — deleting a baseline disarms its cap; "
                "the baseline is re-derived at landing, never "
                "deleted by a change"
            ],
            "",
        )
    sizes, problems = _claimed_size_map(
        rel, ref, base_sizes, claim_sizes, anchor_sizes
    )
    if components:
        component_map, component_problems = _claimed_size_map(
            rel, ref, base_components, claim_components, anchor_components
        )
        problems += component_problems
    else:
        # The caller judges no component tier (script-cap):
        # the base's totals stand as read, and claims on them
        # are not this judgement's to cover or refuse.
        component_map = base_component_map
    dupe_map = dict(base_dupe_map)
    if dupes:
        for name in sorted(claim_dupes):
            cur_paths = _recorded_paths(claim_dupes[name])
            if cur_paths is None:
                continue
            base_paths = base_dupe_map.get(name)
            if base_paths is not None and not (
                set(cur_paths) - set(base_paths)
            ):
                continue
            claim_problems = _dupe_claim_problems(
                rel,
                ref,
                name,
                base_paths,
                cur_paths,
                base_dupes.get(name) or {},
                claim_dupes[name],
                (anchor_dupes or {}).get(name)
                if anchor_dupes is not None
                else None,
            )
            if claim_problems:
                problems += claim_problems
            else:
                dupe_map[name] = cur_paths
    return "anchored", sizes, dupe_map, component_map, problems, ""


def _change_baseline_lines(
    check: str,
    rel: str,
    ref: str,
    recorded: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    measured: dict[str, int],
) -> list[str]:
    """The change judgement's report lines for the size half:
    the standing ratchet's rows, with the verdicts the change
    form gives them — new and grown are the change's own debt,
    and a stale row names its remedy as the landing's, not the
    change's. `measured` is every file the check walked
    (issue #924), as in _baseline_lines."""
    lines = [
        f"change baseline: {rel} as it stands at {ref} records "
        f"{len(recorded)} standing file(s); "
        f"{len(standing)} stand as recorded"
    ]
    for path, size in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"NEW\t{size}\t{path} — over the limit and not in "
            f"the baseline at {ref}"
        )
    for path, size in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"GREW\t{size}\t{path} — the baseline at {ref} "
            f"records {recorded[path]} bytes; growth the change "
            "does not declare is the change's own debt"
        )
    for path, banked in sorted(stale.items()):
        now = measured.get(path)
        if now is not None:
            lines.append(
                f"STALE\t{path} — the baseline at {ref} records "
                f"{banked} bytes, the file now stands at "
                f"{now} bytes; the shrink banks at landing, "
                "not in this change"
            )
        else:
            lines.append(
                f"STALE\t{path} — the baseline at {ref} records "
                f"{banked} bytes, the file is gone; the shrink "
                "banks at landing, not in this change"
            )
    if new or grown:
        lines.append(
            "The change is judged on its own debt: the growth "
            "above stands undeclared in this change. Growth is "
            "declared in the act that causes it, as one of the "
            "change's own steps — the baseline re-saved with "
            "the raise pair (--allow-raise \"<reason>\" "
            "--raise-issue #<issue>), and the growth checks "
            "re-run against current main before the change is "
            "pushed — so the claim stands in the change and "
            "the landing honours it"
        )
    return lines


def _change_dupe_baseline_lines(
    check: str,
    rel: str,
    ref: str,
    recorded: dict[str, list[str]],
    standing: dict[str, list[str]],
    new: dict[str, list[str]],
    grown: dict[str, list[str]],
    stale: dict[str, list[str]],
    current: dict[str, list[str]],
) -> list[str]:
    """The change judgement's report lines for the dupe half,
    mirroring the size half's rows and verdicts."""
    lines = [
        f"change baseline dupes: {rel} as it stands at {ref} "
        f"records {len(recorded)} duplicate basename(s); "
        f"{len(standing)} stand as recorded"
    ]
    for base, paths in sorted(new.items()):
        lines.append(
            f"DUPE-NEW\t{base}\t" + " | ".join(paths)
            + f" — duplicate basename not in the baseline at {ref}"
        )
    for base, paths in sorted(grown.items()):
        lines.append(
            f"DUPE-GREW\t{base}\t" + " | ".join(paths)
            + f" — the baseline at {ref} records "
            + " | ".join(recorded[base])
            + "; more paths than recorded, undeclared, is the "
            "change's own debt"
        )
    for base, seen in sorted(stale.items()):
        now = current.get(base)
        now_desc = " | ".join(now) if now else "resolved or gone"
        lines.append(
            f"DUPE-STALE\t{base}\t— the baseline at {ref} "
            f"records {' | '.join(seen)}, the dupe now stands "
            f"at {now_desc}; the shrink banks at landing, not "
            "in this change"
        )
    if new or grown:
        lines.append(
            "The change is judged on its own debt: the duplicate "
            "above stands undeclared in this change. A duplicate "
            "is declared in the act that causes it, as one of the "
            "change's own steps — the baseline re-saved with "
            "the raise pair (--allow-raise \"<reason>\" "
            "--raise-issue #<issue>), and the growth checks "
            "re-run against current main before the change is "
            "pushed — so the claim stands in the change and "
            "the landing honours it"
        )
    return lines


def _change_component_baseline_lines(
    check: str,
    rel: str,
    ref: str,
    recorded: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    current: dict[str, int],
) -> list[str]:
    """The change judgement's report lines for the component
    tier, mirroring the size half's rows and verdicts."""
    lines = [
        f"change baseline components: {rel} as it stands at "
        f"{ref} records {len(recorded)} component total(s); "
        f"{len(standing)} stand as recorded"
    ]
    for name, total in sorted(new.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"COMPONENT-NEW\t{total}\t{name} — a declared "
            f"component's total is not in the baseline at {ref}"
        )
    for name, total in sorted(grown.items(), key=lambda row: (-row[1], row[0])):
        lines.append(
            f"COMPONENT-GREW\t{total}\t{name} — the baseline "
            f"at {ref} records {recorded[name]} bytes; growth "
            "the change does not declare is the change's own debt"
        )
    for name, banked in sorted(stale.items()):
        now = current.get(name)
        now_desc = f"{now} bytes" if now is not None else "no longer declared"
        lines.append(
            f"COMPONENT-STALE\t{name} — the baseline at {ref} "
            f"records {banked} bytes, the component now stands "
            f"at {now_desc}; the shrink banks at landing, not "
            "in this change"
        )
    if new or grown:
        lines.append(
            "The change is judged on its own debt: the "
            "subsystem's total above stands undeclared in this "
            "change. Growth is declared in the act that causes "
            "it, as one of the change's own steps — the baseline "
            "re-saved with the raise pair (--allow-raise "
            "\"<reason>\" --raise-issue #<issue>), and the "
            "growth checks re-run against current main before "
            "the change is pushed — so the claim stands in "
            "the change and the landing honours it"
        )
    return lines


# --------------------------------------------------------------------------
# landing derivation — baselines re-derived at landing (issue #661)
# --------------------------------------------------------------------------

# A baseline carried as branch content collides at the merge
# whenever a sibling landing moved the same file: both branches
# banked their growth honestly against the same base, and the
# two files meet as a conflict whose remedy is always the same
# — take the merged tree and re-derive the baseline through the
# check's own save on it. This section is that remedy
# mechanised, on the pattern issue #655 set for the changelog
# label: a branch's baseline diff is a claim of measured growth,
# not the baseline itself, and the baseline is assigned at
# landing from the tree that actually lands.
#
# The derivation reads its claims from the three versions a
# merge is made of, all read out of git, never from the working
# file (mid-merge the working file is the conflict itself):
# the baseline at the merge base of HEAD and the incoming ref,
# at HEAD (this branch's claim), and at the incoming ref (the
# landed side's claim). The payload is the merged tree's own
# measured over map, exactly what a plain save on that tree
# would write. Each entry is judged against the union of the
# claims: the greatest size any version recorded for it, the
# union of the paths any version recorded for a dupe. Growth
# the merged tree measures beyond every claim — the merge
# itself combined two changes into more than either landing
# measured — is an upward move under the same discipline as
# any re-save: refused in the standing words without an
# allowance, recorded on the entry under one. Everything else
# the entry carries is the union of what the versions carried:
# extra keys (the fullest claim's record wins a conflict, a
# key standing on only one side is kept) and every version's
# raise records, so no landing's record is lost because the
# other landing touched the same file.
#
# The placement is the writers' own: the checks own their
# saves, so the landing derivation is a save variant in this
# module, composed from the same carry and refusal machinery,
# and each check exposes it through its --save-baseline path
# with --landing-with REF naming the incoming side (a branch,
# origin/main, MERGE_HEAD while a merge stands uncommitted).
# The committed form is unchanged — _store_baseline writes
# what it always writes; only the derivation's inputs differ.
#
# Since issue #735 the derivation also stands on the ordinary
# landing path, not only on the watcher's reconcile path:
# `gameright prove baselines --save --landing-with REF`
# performs it for every baseline that stands in a tree,
# through the same writers. And a derivation is verified
# before it writes: the payload is computed whole, then
# derived a second time against itself as its own claims,
# and written only when the second derivation returns the
# same payload — regeneration clean and idempotent on the
# landed tree, the property the landing checks (issue #731:
# derived content pays no adjudication). A payload that is
# not a fixed point of its own derivation is a defect in the
# derivation, never a state the tree is left standing in:
# the writers return it on a separate channel from the raise
# refusals, and nothing is written.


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


def _baseline_records_at(
    root: Path, ref: str, rel: str
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """The raw baseline records standing at one git ref — no
    records when the file does not stand at the ref. Where
    decision records stand at the ref (issue #1747), the
    fold at the ref is the baseline there."""
    folded, fold_problem = baselinerecords.fold_baseline_at_ref(
        root, rel, ref
    )
    if folded is not None and not fold_problem:
        return _records_from_payload(folded)
    code, text = _git_lines(root, ["show", f"{ref}:{rel}"])
    if code != 0:
        return {}, {}, {}
    return _prior_records_from_text(text)


def landing_claims(
    root: Path, rel: str, ref: str
) -> tuple[
    list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]] | None,
    str,
]:
    """(claims, problem) for a landing derivation of the
    baseline at rel against the incoming ref: claims is the
    three (size records, dupe records, component records)
    triples a merge is made of, in base / ours / theirs
    order — the baseline at the merge base of HEAD and ref,
    at HEAD, and at ref. A version where the baseline does
    not stand contributes no records. A problem means the
    derivation cannot read its claims and must refuse rather
    than guess: git unrunnable, the ref or HEAD unresolvable,
    or no merge base standing between them (two histories
    that share no ancestor have no claims in common to derive
    from)."""
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"]
    )
    if code == -1:
        return None, (
            f"{rel}: the landing derivation could not read its "
            "claims — git itself could not be run on this "
            "machine, so neither side's recorded baseline can "
            "be read. Nothing was written."
        )
    if code != 0:
        return None, (
            f"{rel}: the landing derivation could not read its "
            f"claims — the incoming ref {ref!r} does not "
            "resolve to a commit in this tree's git history, "
            "so the landed side's recorded baseline cannot be "
            "read. Name the ref the merge lands with (a "
            "branch, origin/main, MERGE_HEAD while a merge "
            "stands uncommitted). Nothing was written."
        )
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", "HEAD^{commit}"]
    )
    if code != 0:
        return None, (
            f"{rel}: the landing derivation could not read its "
            "claims — HEAD does not resolve to a commit, so "
            "this branch's recorded baseline cannot be read. "
            "Nothing was written."
        )
    code, base = _git_lines(root, ["merge-base", "HEAD", ref])
    base = base.strip()
    if code != 0 or not base:
        return None, (
            f"{rel}: the landing derivation could not read its "
            f"claims — HEAD and {ref!r} share no merge base, "
            "so the two sides' baselines have no common "
            "ancestor to derive from. Nothing was written."
        )
    claims = [
        _baseline_records_at(root, base, rel),
        _baseline_records_at(root, "HEAD", rel),
        _baseline_records_at(root, ref, rel),
    ]
    return claims, ""


def _landing_size_moves(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    over: dict[str, int],
) -> list[tuple[str, int | None, int]]:
    """[(path, from, to)] — the upward moves a landing
    derivation would make against the union of the claims:
    every measured entry no version recorded (from is None)
    and every entry measured above the greatest size any
    version recorded for it (from is that size). An entry a
    version recorded with an unreadable size is not judged a
    move, as in _size_raise_moves: the derivation repairs
    the record, and repairing is not pardoning."""
    moves: list[tuple[str, int | None, int]] = []
    for path in sorted(over):
        records = [
            sizes[path] for sizes, _dupes, _comps in claims if path in sizes
        ]
        if not records:
            moves.append((path, None, over[path]))
            continue
        recorded = [_recorded_size(record) for record in records]
        if any(size is None for size in recorded):
            continue
        claimed = max(size for size in recorded if size is not None)
        if over[path] > claimed:
            moves.append((path, claimed, over[path]))
    return moves


def _landing_component_moves(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    totals: dict[str, int],
) -> list[tuple[str, int | None, int]]:
    """[(name, from, to)] — the component tier's landing
    moves (issue #748): the size moves' shape over the
    claims' component records — every measured total no
    version recorded, and every total measured above the
    greatest total any version recorded for it."""
    moves: list[tuple[str, int | None, int]] = []
    for name in sorted(totals):
        records = [
            comps[name] for _sizes, _dupes, comps in claims if name in comps
        ]
        if not records:
            moves.append((name, None, totals[name]))
            continue
        recorded = [_recorded_size(record) for record in records]
        if any(size is None for size in recorded):
            continue
        claimed = max(size for size in recorded if size is not None)
        if totals[name] > claimed:
            moves.append((name, claimed, totals[name]))
    return moves


def _component_rise_covered(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    name: str,
    frm: int,
    to: int,
    measured: dict[str, int] | None,
    members: list[str] | None,
) -> bool:
    """Whether a component's landing rise (from the
    greatest total any version claimed, to the merged
    tree's measured total) is covered by the claims' own
    records (issue #1286): every byte of it already
    recorded as some version's claim, so the composition
    needs no raise pair of its own.

    Coverage is judged per member file the owning check
    names. A member standing in some version's size
    records is covered when the merged tree stands it at
    or under the greatest size any version claimed for
    it. The members standing in no version's records —
    files no tier recorded, whose sizes the claims state
    only inside the component totals themselves — are
    covered when their merged total stands no larger
    than the share they held in the fullest claim's
    total: that claim's total less its recorded members'
    greatest claims (an overstatement of the recorded
    share, so the share left to the unrecorded members
    is understated — every approximation errs toward
    refusal). A rise any part of which the claims do not
    cover is not covered, and refuses for a pair as
    before. Unjudged where the save names no members or
    no measurements: coverage is a claim the derivation
    states only on evidence."""
    if measured is None or members is None:
        return False
    greatest: dict[str, int] = {}
    for sizes, _dupes, _comps in claims:
        for path, record in sizes.items():
            size = _recorded_size(record)
            if size is not None:
                greatest[path] = max(size, greatest.get(path, size))
    recorded = [path for path in members if path in greatest]
    for path in recorded:
        if measured.get(path, 0) > greatest[path]:
            return False
    primary: dict[str, dict] | None = None
    primary_pref = -1
    for order, (sizes, _dupes, comps) in enumerate(claims):
        record = comps.get(name)
        if record is None or _recorded_size(record) != frm:
            continue
        pref = (0, 2, 1)[order]
        if pref > primary_pref:
            primary, primary_pref = sizes, pref
    if primary is None:
        return False
    recorded_share = 0
    for path in recorded:
        record = primary.get(path)
        size = _recorded_size(record) if record is not None else None
        recorded_share += size if size is not None else greatest[path]
    merged_recorded = sum(measured.get(path, 0) for path in recorded)
    unrecorded_merged = to - merged_recorded
    unrecorded_share = frm - recorded_share
    return unrecorded_merged <= max(0, unrecorded_share)


def _claims_component_totals(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
) -> dict[str, int]:
    """{component: bytes} — the totals a landing derivation
    carries forward when the save owns no components (a
    caller that judges none, as the Godot cap does): each
    component any version recorded, at the greatest total
    any version recorded for it. A record whose size cannot
    be read carries nothing — the strict loaders refuse
    such a file before any derivation stands on it."""
    totals: dict[str, int] = {}
    for _sizes, _dupes, comps in claims:
        for name, record in comps.items():
            size = _recorded_size(record)
            if size is not None:
                totals[name] = max(size, totals.get(name, size))
    return totals


def _landing_dupe_moves(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    dupes: dict[str, list[str]],
) -> list[tuple[str, list[str] | None, list[str]]]:
    """[(basename, from, to)] — the dupe half of the landing
    moves: every measured dupe no version recorded, and every
    dupe standing at paths beyond the union of the paths any
    version recorded for it (from is that union)."""
    moves: list[tuple[str, list[str] | None, list[str]]] = []
    for base in sorted(dupes):
        records = [
            dupe_records[base]
            for _sizes, dupe_records, _comps in claims
            if base in dupe_records
        ]
        if not records:
            moves.append((base, None, sorted(dupes[base])))
            continue
        recorded = [_recorded_paths(record) for record in records]
        if any(paths is None for paths in recorded):
            continue
        claimed: set[str] = set()
        for paths in recorded:
            if paths is not None:
                claimed |= set(paths)
        if set(dupes[base]) - claimed:
            moves.append((base, sorted(claimed), sorted(dupes[base])))
    return moves


def _landing_carry(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    kind: str,
    name: str,
) -> tuple[dict, list]:
    """(extras, raises) one entry carries into a landing
    derivation: the extra keys the versions' records for it
    carry (the judged keys and the raises list excluded),
    and every version's raise records for it.

    The fullest claim's record is the operative one — the
    record standing at the greatest judged value (a size
    entry's recorded bytes, a dupe's recorded path count, a
    component's recorded total; ties break toward ours, the
    branch being landed, over theirs, over the base) — so
    its value wins where two records set the same key; a key
    standing on only one side's record is kept regardless.
    Raise records ride in base / ours / theirs order, deduped
    by their canonical form: every landing's record
    survives, once."""
    indexed: list[tuple[int, int, dict]] = []
    for order, (sizes, dupe_records, comp_records) in enumerate(claims):
        source = (
            sizes
            if kind == "path"
            else dupe_records
            if kind == "dupe"
            else comp_records
        )
        record = source.get(name)
        if record is None:
            continue
        if kind == "dupe":
            paths = _recorded_paths(record)
            weight = len(paths) if paths is not None else -1
        else:
            judged = _recorded_size(record)
            weight = judged if judged is not None else -1
        preference = (0, 2, 1)[order]
        indexed.append((weight, preference, record))
    if not indexed:
        return {}, []
    judged_keys = (
        {"path", "bytes"}
        if kind == "path"
        else {"dupe", "paths"}
        if kind == "dupe"
        else {"component", "bytes"}
    )
    primary = max(indexed, key=lambda item: (item[0], item[1]))[2]
    extras: dict = {}
    for _weight, _preference, record in indexed:
        for key, value in record.items():
            if key not in judged_keys and key != RAISES_KEY:
                extras.setdefault(key, value)
    for key, value in primary.items():
        if key not in judged_keys and key != RAISES_KEY:
            extras[key] = value
    raises: list = []
    seen: set[str] = set()
    for sizes, dupe_records, comp_records in claims:
        source = (
            sizes
            if kind == "path"
            else dupe_records
            if kind == "dupe"
            else comp_records
        )
        record = source.get(name)
        if record is None:
            continue
        for raise_record in _raises_of(record):
            canon = _canon(raise_record)
            if canon not in seen:
                seen.add(canon)
                raises.append(raise_record)
    return extras, raises


def _claims_from_payload(
    payload: list,
) -> list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]]:
    """The claims a landed payload itself makes, in the
    landing derivation's claims shape: the payload's records
    standing as all three versions. Deriving against these
    claims is deriving the landed baseline again — the
    idempotence verification's second pass."""
    sizes: dict[str, dict] = {}
    dupes: dict[str, dict] = {}
    components: dict[str, dict] = {}
    for record in payload:
        key = _entry_key(record)
        if key is None:
            continue
        kind, name = key
        target = (
            sizes if kind == "path" else dupes if kind == "dupe" else components
        )
        target[name] = record
    triple = (sizes, dupes, components)
    return [triple, triple, triple]


def _landing_idempotence_defect(
    rel: str, payload: list, second: list
) -> list[str]:
    """The defect lines when a landing derivation's payload
    is not a fixed point of its own derivation: the second
    payload — derived against the first standing as its
    claims — beside the first, every entry the second
    derivation would change named. An empty list means the
    derivation is idempotent: deriving the landed baseline
    again changes nothing."""

    def by_key(rows: list) -> dict:
        keyed = {}
        for record in rows:
            key = _entry_key(record)
            if key is not None:
                keyed[key] = _canon(record)
        return keyed

    first, again = by_key(payload), by_key(second)
    changed = sorted(
        key[1]
        for key in set(first) | set(again)
        if first.get(key) != again.get(key)
    )
    if not changed:
        return []
    return [
        f"{rel}: the landing derivation is not idempotent — "
        "deriving the landed baseline again would change "
        f"{len(changed)} "
        f"{'entry' if len(changed) == 1 else 'entries'} "
        f"({', '.join(changed)}), so the landed baseline "
        "would not stand as derived. Nothing was written. "
        "A derived baseline must be a fixed point of its "
        "derivation; this is a defect in the derivation, "
        "not in the tree."
    ]


def _greatest_claim_records(
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
) -> dict[str, dict]:
    """{path: record} — for each size entry any version
    claimed, the record standing at the greatest judged
    size any version recorded for it: the prior shape
    _tracked_sizes judges a landing derivation's tracked
    universe against (issue #924). A record whose size
    cannot be read stands as the path's record only when
    no readable one does — an unreadable claim is not
    judged, as in _landing_size_moves."""
    greatest: dict[str, dict] = {}
    for sizes, _dupes, _comps in claims:
        for path, record in sizes.items():
            standing = greatest.get(path)
            if standing is None:
                greatest[path] = record
                continue
            now = _recorded_size(record)
            held = _recorded_size(standing)
            if now is not None and (held is None or now > held):
                greatest[path] = record
    return greatest


def _landing_size_payload(
    rel: str,
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    over: dict[str, int],
    allowance: tuple[str, str] | None = None,
    *,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
    component_members: dict[str, list[str]] | None = None,
    verify: bool = True,
) -> tuple[list | None, list[str], list[str]]:
    """(payload, refusal lines, defect lines) — the landing
    derivation of a size baseline, computed without writing:
    each entry judged against the union of the claims (see
    the section header), its carried keys and raise records
    the union of what the versions carried. The component
    tier's records derive the same way (issue #748): the
    totals the save owns — or, when it owns none, the totals
    the claims themselves carry, carried forward at their
    greatest claimed value. A component rise the claims'
    own records cover composes without a pair (issue
    #1286; see _component_rise_covered), its record
    carrying the union of the claims' raises for it and
    no synthesized one. When the payload
    is None exactly one line list is non-empty: the refusal
    lines for an upward move beyond every claim (the standing
    never-up words, or the malformed allowance's problem), or
    the defect lines for a derivation that is not idempotent
    — verified here, before anything is written, by deriving
    the payload again against itself as its claims and
    requiring the same payload back.

    The derived entries are the tracked universe against
    the claims (issue #924): the over map plus every claimed
    entry whose merged file stands at or over the greatest
    size any version claimed for it, at its measured size —
    so a claimed band entry derives instead of dropping,
    and growth beyond every claim refuses as it does for
    an over-cap entry. `measured` is every file the owning
    check walked in the merged tree; unmeasured, the over
    map alone is the universe, as before."""
    totals = (
        components
        if components is not None
        else _claims_component_totals(claims)
    )
    banked = _tracked_sizes(
        _greatest_claim_records(claims),
        over,
        over if measured is None else measured,
    )
    moves = _landing_size_moves(claims, banked)
    component_moves = _landing_component_moves(claims, totals)
    covered = {
        name
        for name, frm, to in component_moves
        if allowance is None
        and frm is not None
        and _component_rise_covered(
            claims, name, frm, to, measured,
            (component_members or {}).get(name),
        )
    }
    uncovered = [
        move for move in component_moves if move[0] not in covered
    ]
    if moves or uncovered:
        if allowance is None:
            return None, _raise_refusal_lines(
                rel, moves, []
            ) + _component_refusal_lines(rel, uncovered), []
        problem = _allowance_problem(allowance)
        if problem:
            return None, [problem], []
    moved = {path: (frm, to) for path, frm, to in moves}
    moved_components = {
        name: (frm, to)
        for name, frm, to in component_moves
        if allowance is not None or name not in covered
    }
    payload = []
    for path in sorted(banked):
        extras, raises = _landing_carry(claims, "path", path)
        record: dict = {"path": path, "bytes": banked[path]}
        record.update(extras)
        if path in moved:
            frm, to = moved[path]
            raises = [*raises, _raise_record(frm, to, allowance)]
        if raises:
            record[RAISES_KEY] = raises
        payload.append(record)
    for name in sorted(totals):
        extras, raises = _landing_carry(claims, "component", name)
        record = {"component": name, "bytes": totals[name]}
        record.update(extras)
        if name in moved_components:
            frm, to = moved_components[name]
            raises = [*raises, _raise_record(frm, to, allowance)]
        if raises:
            record[RAISES_KEY] = raises
        payload.append(record)
    if verify:
        second, refused, defect = _landing_size_payload(
            rel,
            _claims_from_payload(payload),
            over,
            components=components,
            measured=measured,
            component_members=component_members,
            verify=False,
        )
        if refused or defect or second is None:
            return None, [], [
                f"{rel}: the landing derivation could not be "
                "verified idempotent — deriving its payload "
                "again, against the payload standing as its "
                "claims, refused where the first derivation "
                "wrote. Nothing was written. This is a defect "
                "in the derivation, not in the tree."
            ]
        defect = _landing_idempotence_defect(rel, payload, second)
        if defect:
            return None, [], defect
    return payload, [], []


def _write_size_baseline_at_landing(
    root: Path,
    rel: str,
    over: dict[str, int],
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    allowance: tuple[str, str] | None = None,
    *,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
    component_members: dict[str, list[str]] | None = None,
) -> tuple[list[str], list[str]]:
    """Write the merged tree's measured over map as the
    baseline at rel, derived at landing: (refusal lines,
    defect lines) — both empty means the file was written,
    the derivation verified idempotent before it wrote."""
    payload, refusal, defect = _landing_size_payload(
        rel, claims, over, allowance, components=components,
        measured=measured, component_members=component_members,
    )
    if payload is None:
        return refusal, defect
    try:
        _store_baseline(root, rel, payload)
    except ValueError as exc:
        # As in the plain writers: the store's refusal is
        # this save's stated refusal, in its own words
        # (issue #1874).
        return [str(exc)], []
    return [], []


def _landing_cap_payload(
    rel: str,
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    over: dict[str, int],
    dupes: dict[str, list[str]],
    allowance: tuple[str, str] | None = None,
    *,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
    component_members: dict[str, list[str]] | None = None,
    verify: bool = True,
) -> tuple[list | None, list[str], list[str]]:
    """(payload, refusal lines, defect lines) — the cap
    writer's landing derivation, computed without writing:
    the size half as in _landing_size_payload, the dupe half
    judged against the union of the paths any version
    recorded, the component tier's records derived from the
    totals the save owns (or the claims' own totals, carried
    forward), the whole verified idempotent the same way
    before anything is written. The size half's derived
    entries are the tracked universe against the claims
    (issue #924), as in _landing_size_payload."""
    totals = (
        components
        if components is not None
        else _claims_component_totals(claims)
    )
    banked = _tracked_sizes(
        _greatest_claim_records(claims),
        over,
        over if measured is None else measured,
    )
    size_moves = _landing_size_moves(claims, banked)
    dupe_moves = _landing_dupe_moves(claims, dupes)
    component_moves = _landing_component_moves(claims, totals)
    covered = {
        name
        for name, frm, to in component_moves
        if allowance is None
        and frm is not None
        and _component_rise_covered(
            claims, name, frm, to, measured,
            (component_members or {}).get(name),
        )
    }
    uncovered = [
        move for move in component_moves if move[0] not in covered
    ]
    if size_moves or dupe_moves or uncovered:
        if allowance is None:
            return None, _raise_refusal_lines(
                rel, size_moves, dupe_moves
            ) + _component_refusal_lines(rel, uncovered), []
        problem = _allowance_problem(allowance)
        if problem:
            return None, [problem], []
    moved_sizes = {path: (frm, to) for path, frm, to in size_moves}
    moved_dupes = {base: (frm, to) for base, frm, to in dupe_moves}
    moved_components = {
        name: (frm, to)
        for name, frm, to in component_moves
        if allowance is not None or name not in covered
    }
    payload = []
    for path in sorted(banked):
        extras, raises = _landing_carry(claims, "path", path)
        record: dict = {"path": path, "bytes": banked[path]}
        record.update(extras)
        if path in moved_sizes:
            frm, to = moved_sizes[path]
            raises = [*raises, _raise_record(frm, to, allowance)]
        if raises:
            record[RAISES_KEY] = raises
        payload.append(record)
    for base in sorted(dupes):
        extras, raises = _landing_carry(claims, "dupe", base)
        record = {"dupe": base, "paths": sorted(dupes[base])}
        record.update(extras)
        if base in moved_dupes:
            frm, to = moved_dupes[base]
            raises = [*raises, _raise_record(frm, to, allowance)]
        if raises:
            record[RAISES_KEY] = raises
        payload.append(record)
    for name in sorted(totals):
        extras, raises = _landing_carry(claims, "component", name)
        record = {"component": name, "bytes": totals[name]}
        record.update(extras)
        if name in moved_components:
            frm, to = moved_components[name]
            raises = [*raises, _raise_record(frm, to, allowance)]
        if raises:
            record[RAISES_KEY] = raises
        payload.append(record)
    if verify:
        second, refused, defect = _landing_cap_payload(
            rel,
            _claims_from_payload(payload),
            over,
            dupes,
            components=components,
            measured=measured,
            component_members=component_members,
            verify=False,
        )
        if refused or defect or second is None:
            return None, [], [
                f"{rel}: the landing derivation could not be "
                "verified idempotent — deriving its payload "
                "again, against the payload standing as its "
                "claims, refused where the first derivation "
                "wrote. Nothing was written. This is a defect "
                "in the derivation, not in the tree."
            ]
        defect = _landing_idempotence_defect(rel, payload, second)
        if defect:
            return None, [], defect
    return payload, [], []


def _write_cap_baseline_at_landing(
    root: Path,
    rel: str,
    over: dict[str, int],
    dupes: dict[str, list[str]],
    claims: list[tuple[dict[str, dict], dict[str, dict], dict[str, dict]]],
    allowance: tuple[str, str] | None = None,
    *,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
    component_members: dict[str, list[str]] | None = None,
) -> tuple[list[str], list[str]]:
    """Write the merged tree's measured over map and dupe
    map as the baseline at rel, derived at landing:
    (refusal lines, defect lines) — both empty means the
    file was written, the derivation verified idempotent
    before it wrote."""
    payload, refusal, defect = _landing_cap_payload(
        rel, claims, over, dupes, allowance, components=components,
        measured=measured, component_members=component_members,
    )
    if payload is None:
        return refusal, defect
    try:
        _store_baseline(root, rel, payload)
    except ValueError as exc:
        # As in the plain writers: the store's refusal is
        # this save's stated refusal, in its own words
        # (issue #1874).
        return [str(exc)], []
    return [], []


# --------------------------------------------------------------------------
# growth ledger — the ledger's derived half, derived at landing (issue #760)
# --------------------------------------------------------------------------

# A consumer may keep its upward baseline moves in a separate
# append-only ledger — design/baseline-growth.json, a list of
# records {baseline, path, from, to, reason, issue} — instead
# of on the entries themselves. DepthDriver's is the standing
# instance (its issue #2096, carried here): its pawl script
# judged the ledger by hand on every change, so every landing
# hand-appended its record to the one shared tail, and
# append-against-append collisions at that tail were the
# ordinary case. This section is the pawl, in the tool, in
# #731's doctrine — a record's fields split by who can author
# them:
#
# - The derived half — {baseline, path, from, to} — is a
#   byte-exact function of the baseline move itself, so no
#   one authors it: the machinery assembles it at landing
#   (assemble_ledger) from the move it verifies, read off
#   the merge base and the landed tree, and appends it as
#   the reconciler's act (the watcher's seam in watchact).
#   A branch never touches the ledger file; two landings
#   cannot collide on a tail neither carries.
#
# - The authored half — {reason, issue} — rides the move it
#   authorises, the way every deliberate raise already
#   carries it: the raise record the save path writes onto
#   the baseline entry under --allow-raise / --raise-issue.
#   Assembly reads the authored half off the landed entry,
#   following the entry's records as they chain across the
#   verified move; a move no record on its entry covers is
#   a rise without its authority, and the assembly refuses
#   it in the pawl's words.
#
# The pawl's adjudications survive as properties of the
# assembled record, judged on the landed tree against a
# ref (ledger_base_problems): a rose entry without its
# record fails; a record without its move fails; the
# records standing at the ref are append-only. Judged:
# the size entries of the baselines this module owns (the
# pawl judged file-cap and docs; script-cap's records are
# the same shape and are judged with them). A repo that
# carries no ledger owes nothing — the file's standing is
# the declaration, and GameRight's own baselines keep
# their records on their entries (issue #472), so no
# ledger stands here.
#
# The writer appends textually: the standing records'
# bytes are history (a consumer's ledger carries the
# serialisations of every era that wrote it), so assembly
# inserts the new records before the closing bracket in
# the canonical record shape and rewrites nothing that
# already stands. An assembly that appends nothing writes
# nothing.

GROWTH_LEDGER = "design/baseline-growth.json"
LEDGER_BASELINES = (FILE_CAP_BASELINE, DOCS_BASELINE, SCRIPT_CAP_BASELINE)


def _parse_ledger_text(
    text: str | None,
) -> tuple[list[dict] | None, str]:
    """(records | None, problem) for ledger text read from a
    tree or a git ref: None records means the ledger does
    not stand there — no records yet, a state, not a
    failure. A file that stands but cannot be read as a
    JSON list of record objects is a problem in plain
    words: a broken ledger must never silently read as no
    ledger."""
    if text is None:
        return None, ""
    try:
        data = json.loads(text)
    except ValueError as exc:
        return None, f"{GROWTH_LEDGER} cannot be read as JSON: {exc}"
    if not isinstance(data, list) or any(
        not isinstance(record, dict) for record in data
    ):
        return None, (
            f"{GROWTH_LEDGER} must be a JSON list of record objects"
        )
    return data, ""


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


def _ledger_inputs(
    root: Path, ref: str
) -> tuple[dict[str, dict[str, int] | None], list[dict], list[str]]:
    """(base size maps, the ledger's records at the ref,
    problems) — the reads at the ref a ledger judgement
    or assembly is made of: each size baseline's entries
    at the ref (None where the file does not stand
    there), and the ledger as it stood at the ref (no
    records where it did not stand — its introduction
    is judged whole, the pawl's rule). A read that
    cannot be made is a problem in plain words, never a
    silent pass."""
    problems: list[str] = []
    base_maps: dict[str, dict[str, int] | None] = {}
    for rel in LEDGER_BASELINES:
        code, text = _git_lines(root, ["show", f"{ref}:{rel}"])
        if code != 0:
            base_maps[rel] = None
            continue
        entries, _records, problem = _parse_size_records_text(text, rel)
        if problem:
            problems.append(f"at the ledger base {ref}: {problem}")
            base_maps[rel] = None
        else:
            base_maps[rel] = entries
    base_ledger: list[dict] = []
    code, text = _git_lines(root, ["show", f"{ref}:{GROWTH_LEDGER}"])
    records, problem = _parse_ledger_text(text if code == 0 else None)
    if problem:
        problems.append(f"at the ledger base {ref}: {problem}")
    elif records is not None:
        base_ledger = records
    return base_maps, base_ledger, problems


def _standing_ledger_state(
    root: Path,
) -> tuple[
    dict[str, dict[str, int] | None],
    dict[str, dict[str, dict]],
    list[dict] | None,
    str,
]:
    """(standing size maps, standing entry records, the
    standing ledger's records, problem) — the landed
    tree's half of a ledger judgement or assembly. The
    ledger records are None when no ledger stands."""
    maps: dict[str, dict[str, int] | None] = {}
    records_by_rel: dict[str, dict[str, dict]] = {}
    problem = ""
    for rel in LEDGER_BASELINES:
        path = root / rel
        if not path.is_file():
            maps[rel] = None
            records_by_rel[rel] = {}
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            return maps, records_by_rel, None, (
                f"the size baseline at {rel} could not be read: {exc}"
            )
        entries, records, parse_problem = _parse_size_records_text(text, rel)
        if parse_problem:
            return maps, records_by_rel, None, parse_problem
        maps[rel] = entries
        records_by_rel[rel] = records or {}
    target = root / GROWTH_LEDGER
    if not target.is_file():
        return maps, records_by_rel, None, problem
    try:
        text = target.read_text(encoding="utf-8-sig")
    except OSError as exc:
        return maps, records_by_rel, None, (
            f"{GROWTH_LEDGER} could not be read: {exc}"
        )
    records, parse_problem = _parse_ledger_text(text)
    if parse_problem:
        return maps, records_by_rel, None, parse_problem
    return maps, records_by_rel, records, problem


def ledger_base_problems(root: Path, ref: str) -> list[str]:
    """The growth ledger judged on the standing tree
    against a git ref (issue #760): the pawl's
    adjudications as properties of the assembled record —
    the problem lines, empty for a pass. A tree carrying
    no ledger is judged nothing and owes nothing: the
    empty list, on the declaration rule. A base that
    cannot be read is a failure in plain words, never a
    silent pass."""
    if not (root / GROWTH_LEDGER).is_file():
        return []
    problem = _ledger_ref_problem(root, ref)
    if problem:
        return [problem]
    base_maps, base_records, problems = _ledger_inputs(root, ref)
    if problems:
        return problems
    head_maps, _records, head_records, problem = _standing_ledger_state(root)
    if problem:
        return [problem]
    if head_records is None:
        return []
    return _ledger_problems(
        base_maps, head_maps, base_records, head_records, ref
    )


def _ledger_chain(
    entry: dict, frm: int | None, to: int
) -> list[dict] | None:
    """The raise records standing on one baseline entry
    that chain across a verified move — each taken in
    standing order, each starting where the last ended,
    the walk ending exactly at the move's end — or None
    when the entry's records do not cover the move: the
    move then rose without its authored half standing on
    the entry, and there is nothing to assemble its
    ledger record from."""
    chain: list[dict] = []
    current = frm
    for record in _raises_of(entry):
        if current == to:
            break
        if (
            isinstance(record, dict)
            and record.get("from") == current
            and isinstance(record.get("to"), int)
            and not isinstance(record.get("to"), bool)
        ):
            chain.append(record)
            current = record["to"]
    return chain if current == to else None


def _append_ledger_records(root: Path, appended: list[dict]) -> None:
    """Append records to the standing ledger textually:
    the new records are inserted before the closing
    bracket in the canonical record shape, and every
    byte that already stands stands untouched — the
    ledger's history carries the serialisations of every
    era that wrote it, and a re-serialisation of the
    whole file is exactly the incident the ledger's
    keepers recorded. An empty ledger (a bare list) is
    written whole, in the same shape."""
    target = root / GROWTH_LEDGER
    text = target.read_text(encoding="utf-8-sig")
    rendered = []
    for record in appended:
        body = json.dumps(record, indent=2, ensure_ascii=False)
        rendered.append(
            "\n".join("  " + line for line in body.splitlines())
        )
    joined = ",\n".join(rendered)
    stripped = text.rstrip()
    if json.loads(text) == []:
        # A declared ledger standing empty, in whatever
        # spacing its declaration chose: written whole.
        target.write_text(
            "[\n" + joined + "\n]\n", encoding="utf-8"
        )
        return
    if not stripped.endswith("]"):
        # _parse_ledger_text already read this file as a
        # list, so its last byte is the closing bracket;
        # anything else is a shape this writer does not
        # touch.
        raise ValueError(f"{GROWTH_LEDGER} does not end with its bracket")
    head = stripped[:-1].rstrip()
    target.write_text(
        head + ",\n" + joined + "\n]\n", encoding="utf-8"
    )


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
