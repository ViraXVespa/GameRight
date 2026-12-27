from __future__ import annotations
from pathlib import Path
from .component import RAISES_KEY, _baseline_file_state, _component_payload, _component_raise_moves, _component_refusal_lines, _raise_record, _raises_of, _tracked_sizes
from .componentcovered import _component_rise_covered
from .raises import _allowance_problem, _raise_refusal_lines, _size_raise_moves
from .baselinecap import _dupe_raise_moves
from .baseline import _prior_baseline_entries
from .baselineform import _store_baseline


def _write_cap_baseline(
    root: Path,
    rel: str,
    over: dict[str, int],
    dupes: dict[str, list[str]],
    allowance: tuple[str, str] | None = None,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
    component_members: dict[str, list[str]] | None = None,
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

    A component rise the standing claims cover banks
    without the pair and without an authored record (issue
    #2026): the coverage rule the landing derivation
    applies (_component_rise_covered, #1286), judged
    against the baseline's own standing records — the
    claims the merge-up left standing in this tree — with
    `component_members` naming each component's files.
    A rise any part of which the claims do not cover
    refuses without the pair exactly as before; size
    entries and dupes are judged by the ratchet alone,
    as before.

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
    claims = [(prior, prior_dupes, prior_components)]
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
            return _raise_refusal_lines(
                rel, size_moves, dupe_moves
            ) + _component_refusal_lines(rel, uncovered)
        problem = _allowance_problem(allowance)
        if problem:
            return [problem]
    moved_sizes = {path: (frm, to) for path, frm, to in size_moves}
    moved_dupes = {base: (frm, to) for base, frm, to in dupe_moves}
    moved_components = {
        name: (frm, to)
        for name, frm, to in component_moves
        if allowance is not None or name not in covered
    }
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
