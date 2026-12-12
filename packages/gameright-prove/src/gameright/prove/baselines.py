"""Size baselines — the warnscan ratchet for the size checks.

Shared by the docs-size and file-cap families (``docssize`` and
``filecap``): a committed JSON baseline records the standing
over-cap files, and the checks ratchet against it. Split out of
``prove.py`` along the check boundaries (issue #307); semantics
unchanged.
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


def _write_size_baseline(root: Path, rel: str, over: dict[str, int]) -> None:
    """Write the standing over map as a baseline file: the records
    sorted by path, so the file diffs cleanly as debt is paid down."""
    payload = [{"path": path, "bytes": over[path]} for path in sorted(over)]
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
