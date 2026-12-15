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
"""
from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from pathlib import Path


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
# shrank but still stands over it, or vanished — which fails with
# the re-save remedy, so the baseline only ever shrinks
# (shrink-only: the doc-dupes allow file's stale-entry rule, the
# warnscan baseline's ratchet, one shape). No baseline file, no
# ratchet: the checks behave exactly as they did before it existed.
# The baseline is data in the tree, written by the check's own
# --save-baseline, never by hand-tuning the caps it ratchets
# against.

FILE_CAP_BASELINE = "design/file-cap-baseline.json"
DOCS_BASELINE = "design/docs-baseline.json"
SCRIPT_CAP_BASELINE = "design/script-cap-baseline.json"


def _load_size_baseline(root: Path, rel: str) -> tuple[dict[str, int] | None, str]:
    """({path: bytes} | None, problem) for a size baseline file.

    None entries means no baseline file stands at rel — the
    ratchet simply does not engage. A file that stands but cannot
    be read as a list of {"path", "bytes"} records is a problem
    in plain words: a broken baseline must never silently read
    as no baseline, or the ratchet would acquit nothing and the
    failure would look like new debt everywhere."""
    path = root / rel
    if not path.is_file():
        return None, ""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return None, f"the size baseline at {rel} could not be read: {exc}"
    if not isinstance(data, list):
        return None, (
            f"the size baseline at {rel} must be a JSON list of "
            '{"path", "bytes"} records, one per standing file'
        )
    entries: dict[str, int] = {}
    for index, entry in enumerate(data):
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("path"), str)
            or not entry.get("path")
            or not isinstance(entry.get("bytes"), int)
            or isinstance(entry.get("bytes"), bool)
        ):
            return None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"} record naming a file and its size'
            )
        entries[entry["path"]] = entry["bytes"]
    return entries, ""


def _prior_baseline_entries(
    root: Path, rel: str
) -> tuple[dict[str, dict], dict[str, dict]]:
    """({path: record}, {dupe: record}) — the raw records standing
    at rel, for a re-save to carry forward (issue #463).

    Lenient where the loaders are strict: a file that stands but
    cannot be read as a list of records carries nothing forward,
    because a re-save is also the remedy for a broken baseline
    and must never refuse to write. Records are keyed by their
    "path" / "dupe" when it names one; a later record for the
    same name stands over an earlier one, as in the loaders."""
    path = root / rel
    if not path.is_file():
        return {}, {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}, {}
    if not isinstance(data, list):
        return {}, {}
    sizes: dict[str, dict] = {}
    dupes: dict[str, dict] = {}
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
    return sizes, dupes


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
    "path" for a size record, its "dupe" for a dupe record —
    the _prior_baseline_entries keying; None when the record
    names neither and so stands outside the writers' payload
    entirely."""
    if isinstance(record, dict):
        name = record.get("path")
        if isinstance(name, str) and name:
            return "path", name
        name = record.get("dupe")
        if isinstance(name, str) and name:
            return "dupe", name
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
    """Write payload as the baseline file at rel, in the
    standing file's own form wherever the save changes
    nothing (issue #562)."""
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(_baseline_text(root, rel, payload), encoding="utf-8")


def _write_size_baseline(
    root: Path,
    rel: str,
    over: dict[str, int],
    allowance: tuple[str, str] | None = None,
) -> list[str]:
    """Write the standing over map as a baseline file: the records
    sorted by path, so the file diffs cleanly as debt is paid down.

    A record that already stands for a path is carried forward
    whole — only its "bytes" is updated to the measured size —
    so keys the writer does not judge by (a "note", any extra
    annotation) survive the re-save untouched (issue #463).
    The entry's form survives too: an entry the save does not
    change is written back in its standing text, byte for
    byte, so the file's diff is exactly the save's own deltas
    (issue #562; see the entry-form section above).

    Returns the refusal lines when the re-save is refused under
    the never-up ratchet (issue #472; see the raise-records
    section below): an empty list means the file was written."""
    prior, _prior_dupes = _prior_baseline_entries(root, rel)
    moves: list[tuple[str, int | None, int]] = []
    if _baseline_file_state(root, rel) == "stands":
        moves = _size_raise_moves(prior, over)
    if moves:
        if allowance is None:
            return _raise_refusal_lines(rel, moves, [])
        problem = _allowance_problem(allowance)
        if problem:
            return [problem]
    moved = {path: (frm, to) for path, frm, to in moves}
    payload = []
    for path in sorted(over):
        record = dict(prior.get(path) or {"path": path})
        record["path"] = path
        record["bytes"] = over[path]
        if path in moved:
            frm, to = moved[path]
            record[RAISES_KEY] = [
                *_raises_of(record),
                _raise_record(frm, to, allowance),
            ]
        payload.append(record)
    _store_baseline(root, rel, payload)
    return []


def _baseline_split(
    over: dict[str, int], baseline: dict[str, int]
) -> tuple[dict[str, int], dict[str, int], dict[str, int], dict[str, int]]:
    """(standing, new, grown, stale) of an over map against a baseline.

    standing: recorded, at exactly the recorded size. new: over,
    never recorded. grown: recorded, now larger than recorded.
    stale: recorded, but the file now stands smaller (still over
    or back under the cap) or is gone — the entry no longer
    stands, and the baseline must be re-saved to bank the shrink."""
    standing: dict[str, int] = {}
    new: dict[str, int] = {}
    grown: dict[str, int] = {}
    for path, size in over.items():
        recorded = baseline.get(path)
        if recorded is None:
            new[path] = size
        elif size == recorded:
            standing[path] = size
        elif size > recorded:
            grown[path] = size
    stale = {
        path: recorded
        for path, recorded in baseline.items()
        if over.get(path) is None or over[path] < recorded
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


def _baseline_lines(
    check: str,
    rel: str,
    baseline: dict[str, int],
    standing: dict[str, int],
    new: dict[str, int],
    grown: dict[str, int],
    stale: dict[str, int],
    over: dict[str, int],
) -> list[str]:
    """The ratchet's report lines, shared by both size checks."""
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
        now = over.get(path)
        now_desc = f"{now} bytes" if now is not None else "under the limit or gone"
        lines.append(
            f"STALE\t{path} — the baseline records {recorded} bytes, "
            f"the file now stands at {now_desc}"
        )
    if new or grown or stale:
        lines.append(
            "The baseline is the standing debt, not a pardon: pay the "
            "new debt down, or — after a deliberate change — re-save "
            f"it with: gameright prove {check} --save-baseline {rel}"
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
) -> tuple[dict[str, int] | None, dict[str, list[str]] | None, str]:
    """({path: bytes} | None, {basename: [paths]} | None, problem).

    None maps mean no baseline file stands at rel — the ratchet
    simply does not engage. A file that stands but cannot be
    read as a list of {"path", "bytes"} and {"dupe", "paths"}
    records is a problem in plain words, on the size loader's
    reasoning: a broken baseline must never silently read as no
    baseline."""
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
            '{"path", "bytes"} and {"dupe", "paths"} records'
        )
    sizes: dict[str, int] = {}
    dupes: dict[str, list[str]] = {}
    for index, entry in enumerate(data):
        if not isinstance(entry, dict):
            return None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"} or {"dupe", "paths"} record'
            )
        if "path" in entry or "bytes" in entry:
            if (
                not isinstance(entry.get("path"), str)
                or not entry.get("path")
                or not isinstance(entry.get("bytes"), int)
                or isinstance(entry.get("bytes"), bool)
            ):
                return None, None, (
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
                return None, None, (
                    f"the size baseline at {rel} entry {index + 1} is not a "
                    '{"dupe", "paths"} record naming a duplicate basename '
                    "and the paths it stands at"
                )
            dupes[entry["dupe"]] = sorted(paths)
        else:
            return None, None, (
                f"the size baseline at {rel} entry {index + 1} is not a "
                '{"path", "bytes"} or {"dupe", "paths"} record'
            )
    return sizes, dupes, ""


def _write_cap_baseline(
    root: Path,
    rel: str,
    over: dict[str, int],
    dupes: dict[str, list[str]],
    allowance: tuple[str, str] | None = None,
) -> list[str]:
    """Write the standing over map and dupe map as one baseline
    file: size records sorted by path, then dupe records sorted
    by basename with their paths sorted, so the file diffs
    cleanly as debt is paid down.

    As in the size writer, a record that already stands — for a
    path, or for a duplicate basename — is carried forward whole
    with only the judged value ("bytes" / "paths") updated, so
    a "note" or any other extra key survives the re-save
    untouched (issue #463), in its standing text form as well
    as its content (issue #562).

    Returns the refusal lines when the re-save is refused under
    the never-up ratchet (issue #472), for either half of the
    file: an empty list means the file was written."""
    prior, prior_dupes = _prior_baseline_entries(root, rel)
    size_moves: list[tuple[str, int | None, int]] = []
    dupe_moves: list[tuple[str, list[str] | None, list[str]]] = []
    if _baseline_file_state(root, rel) == "stands":
        size_moves = _size_raise_moves(prior, over)
        dupe_moves = _dupe_raise_moves(prior_dupes, dupes)
    if size_moves or dupe_moves:
        if allowance is None:
            return _raise_refusal_lines(rel, size_moves, dupe_moves)
        problem = _allowance_problem(allowance)
        if problem:
            return [problem]
    moved_sizes = {path: (frm, to) for path, frm, to in size_moves}
    moved_dupes = {base: (frm, to) for base, frm, to in dupe_moves}
    payload = []
    for path in sorted(over):
        record = dict(prior.get(path) or {"path": path})
        record["path"] = path
        record["bytes"] = over[path]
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
    _store_baseline(root, rel, payload)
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
    if new or grown or stale:
        lines.append(
            "The baseline is the standing debt, not a pardon: pay the "
            "new debt down, or — after a deliberate change — re-save "
            f"it with: gameright prove {check} --save-baseline {rel}"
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
    the entry, and the old and new values, and the two ways
    forward: bring the debt down, or record the raise."""
    lines: list[str] = []
    for path, frm, to in size_moves:
        if frm is None:
            lines.append(
                f"{rel}: {path} is a new baseline entry at {to} "
                "bytes — a new entry is an upward move, and "
                "baselines only ever move down. Bring the file "
                "under the limit, or record the new entry in "
                "this same save with --allow-raise \"<reason>\" "
                "--raise-issue #<issue>."
            )
        else:
            lines.append(
                f"{rel}: {path} would rise {frm} -> {to} bytes "
                "in this re-save — baselines only ever move "
                "down. Bring the file down, or record the "
                "deliberate raise in this same save with "
                "--allow-raise \"<reason>\" --raise-issue #<issue>."
            )
    for base, frm, to in dupe_moves:
        if frm is None:
            lines.append(
                f"{rel}: {base} is a new duplicate-basename "
                f"entry ({' | '.join(to)}) — a new entry is an "
                "upward move, and baselines only ever move "
                "down. Resolve the duplicate, or record the new "
                "entry in this same save with --allow-raise "
                "\"<reason>\" --raise-issue #<issue>."
            )
        else:
            lines.append(
                f"{rel}: the duplicate basename {base} would "
                f"stand at more paths than recorded "
                f"({' | '.join(frm)} -> {' | '.join(to)}) in "
                "this re-save — baselines only ever move down. "
                "Resolve the added paths, or record the "
                "deliberate raise in this same save with "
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
    lines' own: bring the debt down, or record the deliberate
    raise in the same save with the two flags. With an
    allowance standing, the refusal was the allowance's own
    shape, and the remedy is the record shape it must take."""
    if allowance is None:
        return (
            'bring the debt down, or record the deliberate '
            'raise in this same save with --allow-raise '
            '"<reason>" --raise-issue #<issue>'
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
    (a git ref, for the base check). Dupe records are skipped
    — the base check judges size entries only, as the pawl
    did; anything else unreadable is a problem in plain
    words, on the loaders' reasoning."""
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
        if isinstance(entry, dict) and "path" not in entry and "dupe" in entry:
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
    base_entries, base_records, problem = _parse_size_records_text(
        show.stdout, rel
    )
    if problem:
        return [f"at the baseline base {ref}: {problem}"]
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
