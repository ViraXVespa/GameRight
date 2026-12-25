from __future__ import annotations
import json
from pathlib import Path
from .baselineform import _recorded_size
from .baseline import _standing_payload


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


RAISES_KEY = "raises"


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


def _raises_of(record: dict) -> list:
    """The raise records standing on a baseline entry (its
    "raises" list), as a list — anything else reads as no
    records standing. The records themselves are judged by
    the base check, not assumed well-formed here."""
    raises = record.get(RAISES_KEY)
    return list(raises) if isinstance(raises, list) else []
