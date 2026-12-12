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
"""
from __future__ import annotations

import json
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


def _write_size_baseline(root: Path, rel: str, over: dict[str, int]) -> None:
    """Write the standing over map as a baseline file: the records
    sorted by path, so the file diffs cleanly as debt is paid down.

    A record that already stands for a path is carried forward
    whole — only its "bytes" is updated to the measured size —
    so keys the writer does not judge by (a "note", any extra
    annotation) survive the re-save untouched (issue #463)."""
    prior, _prior_dupes = _prior_baseline_entries(root, rel)
    payload = []
    for path in sorted(over):
        record = dict(prior.get(path) or {"path": path})
        record["path"] = path
        record["bytes"] = over[path]
        payload.append(record)
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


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
    root: Path, rel: str, over: dict[str, int], dupes: dict[str, list[str]]
) -> None:
    """Write the standing over map and dupe map as one baseline
    file: size records sorted by path, then dupe records sorted
    by basename with their paths sorted, so the file diffs
    cleanly as debt is paid down.

    As in the size writer, a record that already stands — for a
    path, or for a duplicate basename — is carried forward whole
    with only the judged value ("bytes" / "paths") updated, so
    a "note" or any other extra key survives the re-save
    untouched (issue #463)."""
    prior, prior_dupes = _prior_baseline_entries(root, rel)
    payload = []
    for path in sorted(over):
        record = dict(prior.get(path) or {"path": path})
        record["path"] = path
        record["bytes"] = over[path]
        payload.append(record)
    for base in sorted(dupes):
        record = dict(prior_dupes.get(base) or {"dupe": base})
        record["dupe"] = base
        record["paths"] = sorted(dupes[base])
        payload.append(record)
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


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
