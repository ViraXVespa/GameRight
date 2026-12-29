from __future__ import annotations
from pathlib import Path
from .component import RAISES_KEY, _component_refusal_lines, _raise_record, _tracked_sizes
from .raises import _allowance_problem, _raise_refusal_lines
from .componentcovered import _claims_component_totals, _component_rise_covered
from .landingcarry import _claims_from_payload, _greatest_claim_records, _landing_carry, _landing_idempotence_defect
from .landing import _landing_component_moves, _landing_size_moves
from .baselineform import _store_baseline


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
        extras, raises, carry_problem = _landing_carry(claims, "path", path, rel)
        if carry_problem:
            return None, [], [carry_problem]
        record: dict = {"path": path, "bytes": banked[path]}
        record.update(extras)
        if path in moved:
            frm, to = moved[path]
            raises = [*raises, _raise_record(frm, to, allowance)]
        if raises:
            record[RAISES_KEY] = raises
        payload.append(record)
    for name in sorted(totals):
        extras, raises, carry_problem = _landing_carry(claims, "component", name, rel)
        if carry_problem:
            return None, [], [carry_problem]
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
        _store_baseline(root, rel, payload, landing=True)
    except ValueError as exc:
        # As in the plain writers: the store's refusal is
        # this save's stated refusal, in its own words
        # (issue #1874).
        return [str(exc)], []
    return [], []
