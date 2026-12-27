from __future__ import annotations
from pathlib import Path
from .component import RAISES_KEY, _baseline_file_state, _component_payload, _component_raise_moves, _component_refusal_lines, _raise_record, _raises_of, _tracked_sizes
from .componentcovered import _component_rise_covered
from .raises import _allowance_problem, _raise_refusal_lines, _size_raise_moves
from .baseline import _prior_baseline_entries
from .baselineform import _store_baseline


def _write_size_baseline(
    root: Path,
    rel: str,
    over: dict[str, int],
    allowance: tuple[str, str] | None = None,
    components: dict[str, int] | None = None,
    measured: dict[str, int] | None = None,
    component_members: dict[str, list[str]] | None = None,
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

    A component rise the standing claims cover banks
    without the pair and without an authored record (issue
    #2026): the coverage rule the landing derivation
    applies (_component_rise_covered, #1286), judged
    against the baseline's own standing records — the
    claims the merge-up left standing in this tree — with
    `component_members` naming each component's files.
    A rise any part of which the claims do not cover
    refuses without the pair exactly as before; size
    entries are judged by the ratchet alone, as before.

    Returns the refusal lines when the re-save is refused under
    the never-up ratchet (issue #472; see the raise-records
    section below): an empty list means the file was written."""
    prior, prior_dupes, prior_components = _prior_baseline_entries(root, rel)
    banked = _tracked_sizes(prior, over, over if measured is None else measured)
    moves: list[tuple[str, int | None, int]] = []
    component_moves: list[tuple[str, int | None, int]] = []
    if _baseline_file_state(root, rel) == "stands":
        moves = _size_raise_moves(prior, banked)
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
    if moves or uncovered:
        if allowance is None:
            return _raise_refusal_lines(
                rel, moves, []
            ) + _component_refusal_lines(rel, uncovered)
        problem = _allowance_problem(allowance)
        if problem:
            return [problem]
    moved = {path: (frm, to) for path, frm, to in moves}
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
